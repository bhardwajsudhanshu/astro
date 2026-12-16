import 'dart:async';
import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../config/app_config.dart';

class InsufficientCreditsException implements Exception {
  InsufficientCreditsException({
    required this.walletCredits,
    required this.requiredCredits,
  });

  final int walletCredits;
  final int requiredCredits;

  @override
  String toString() =>
      'Insufficient credits: $walletCredits remaining, $requiredCredits required.';
}

class TokenStorage {
  TokenStorage() : _storage = const FlutterSecureStorage();

  final FlutterSecureStorage _storage;

  static const _accessKey = 'astroai_access_token';
  static const _refreshKey = 'astroai_refresh_token';

  Future<void> saveTokens({
    required String accessToken,
    required String refreshToken,
  }) async {
    await _storage.write(key: _accessKey, value: accessToken);
    await _storage.write(key: _refreshKey, value: refreshToken);
  }

  Future<String?> getAccessToken() => _storage.read(key: _accessKey);
  Future<String?> getRefreshToken() => _storage.read(key: _refreshKey);

  Future<void> clear() async {
    await _storage.delete(key: _accessKey);
    await _storage.delete(key: _refreshKey);
  }
}

class ApiClient {
  ApiClient({required this.tokenStorage}) {
    dio = Dio(
      BaseOptions(
        baseUrl: AppConfig.apiBaseUrl,
        connectTimeout: const Duration(seconds: 15),
        receiveTimeout: const Duration(seconds: 90),
        headers: const {'Accept': 'application/json'},
      ),
    );

    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          final token = await tokenStorage.getAccessToken();
          if (token != null && token.isNotEmpty) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          handler.next(options);
        },
        onError: (err, handler) async {
          final status = err.response?.statusCode;
          final alreadyRetried = err.requestOptions.extra['_retried'] == true;
          if (status == 401 && !alreadyRetried) {
            final refreshed = await _tryRefreshToken();
            if (refreshed) {
              final retryOpts = err.requestOptions;
              retryOpts.extra['_retried'] = true;
              final newToken = await tokenStorage.getAccessToken();
              retryOpts.headers['Authorization'] = 'Bearer $newToken';
              final response = await dio.fetch<dynamic>(retryOpts);
              handler.resolve(response);
              return;
            }
          }
          handler.next(err);
        },
      ),
    );
  }

  final TokenStorage tokenStorage;
  late final Dio dio;
  Completer<bool>? _refreshCompleter;

  Future<bool> _tryRefreshToken() async {
    if (_refreshCompleter != null) {
      return _refreshCompleter!.future;
    }
    _refreshCompleter = Completer<bool>();
    try {
      final refreshToken = await tokenStorage.getRefreshToken();
      if (refreshToken == null || refreshToken.isEmpty) {
        _refreshCompleter!.complete(false);
        return false;
      }
      final rawDio = Dio(BaseOptions(baseUrl: AppConfig.apiBaseUrl));
      final resp = await rawDio.post<Map<String, dynamic>>(
        '/auth/refresh',
        data: {'refresh_token': refreshToken},
      );
      final data = resp.data;
      if (data == null || data['access_token'] == null) {
        await tokenStorage.clear();
        _refreshCompleter!.complete(false);
        return false;
      }
      await tokenStorage.saveTokens(
        accessToken: data['access_token'] as String,
        refreshToken: (data['refresh_token'] as String?) ?? refreshToken,
      );
      _refreshCompleter!.complete(true);
      return true;
    } catch (_) {
      await tokenStorage.clear();
      _refreshCompleter!.complete(false);
      return false;
    } finally {
      _refreshCompleter = null;
    }
  }

  /// Stream Server-Sent Events (SSE) incrementally from the FastAPI chat endpoint.
  Stream<({String event, Map<String, dynamic> data})> streamSsePost(
    String path, {
    required Map<String, dynamic> body,
  }) async* {
    Response<ResponseBody> response;
    try {
      response = await dio.post<ResponseBody>(
        path,
        data: body,
        options: Options(
          responseType: ResponseType.stream,
          headers: const {'Accept': 'text/event-stream'},
        ),
      );
    } on DioException catch (e) {
      if (e.response?.statusCode == 402) {
        final rawBody = e.response?.data;
        if (rawBody is ResponseBody) {
          final bytes = await rawBody.stream.fold<List<int>>(
            <int>[],
            (acc, chunk) => acc..addAll(chunk),
          );
          final parsed = jsonDecode(utf8.decode(bytes)) as Map<String, dynamic>;
          final detail = parsed['detail'] as Map<String, dynamic>? ?? {};
          throw InsufficientCreditsException(
            walletCredits: (detail['wallet_credits'] as num?)?.toInt() ?? 0,
            requiredCredits: (detail['required_credits'] as num?)?.toInt() ?? 1,
          );
        }
        throw InsufficientCreditsException(walletCredits: 0, requiredCredits: 1);
      }
      rethrow;
    }

    final stream = response.data?.stream;
    if (stream == null) return;

    final lines = utf8.decoder
        .bind(stream.map((chunk) => chunk.toList()))
        .transform(const LineSplitter());

    String currentEvent = 'message';
    final dataBuffer = StringBuffer();

    await for (final line in lines) {
      if (line.isEmpty) {
        if (dataBuffer.isNotEmpty) {
          final rawJson = dataBuffer.toString().trim();
          dataBuffer.clear();
          try {
            final decoded = jsonDecode(rawJson) as Map<String, dynamic>;
            yield (event: currentEvent, data: decoded);
          } catch (_) {
            // Skip malformed heartbeat frames
          }
        }
        currentEvent = 'message';
        continue;
      }
      if (line.startsWith('event:')) {
        currentEvent = line.substring(6).trim();
      } else if (line.startsWith('data:')) {
        dataBuffer.writeln(line.substring(5).trim());
      }
    }
  }
}

final tokenStorageProvider = Provider<TokenStorage>((ref) => TokenStorage());

final apiClientProvider = Provider<ApiClient>(
  (ref) => ApiClient(tokenStorage: ref.watch(tokenStorageProvider)),
);
