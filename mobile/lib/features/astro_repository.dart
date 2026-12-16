import 'dart:io';

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:path_provider/path_provider.dart';

import '../core/network/api_client.dart';
import 'auth/domain/auth_models.dart';
import 'chat/domain/chat_models.dart';
import 'kundli/domain/kundli_models.dart';
import 'numerology/domain/numerology_models.dart';
import 'palmistry/domain/palmistry_models.dart';

class AstroRepository {
  AstroRepository(this._client);

  final ApiClient _client;

  Future<UserModel> login({
    required String identifier,
    required String password,
  }) async {
    final resp = await _client.dio.post<Map<String, dynamic>>(
      '/auth/login',
      data: {'identifier': identifier, 'password': password},
    );
    final data = resp.data!;
    await _client.tokenStorage.saveTokens(
      accessToken: data['access_token'] as String,
      refreshToken: data['refresh_token'] as String,
    );
    return UserModel.fromJson(data['user'] as Map<String, dynamic>);
  }

  Future<UserModel> register({
    String? email,
    String? phone,
    required String password,
    required String fullName,
    String? gender,
    String preferredLanguage = 'en',
  }) async {
    final resp = await _client.dio.post<Map<String, dynamic>>(
      '/auth/register',
      data: {
        if (email != null && email.isNotEmpty) 'email': email,
        if (phone != null && phone.isNotEmpty) 'phone': phone,
        'password': password,
        'full_name': fullName,
        if (gender != null) 'gender': gender,
        'preferred_language': preferredLanguage,
      },
    );
    final data = resp.data!;
    await _client.tokenStorage.saveTokens(
      accessToken: data['access_token'] as String,
      refreshToken: data['refresh_token'] as String,
    );
    return UserModel.fromJson(data['user'] as Map<String, dynamic>);
  }

  Future<UserModel> fetchMe() async {
    final resp = await _client.dio.get<Map<String, dynamic>>('/auth/me');
    return UserModel.fromJson(resp.data!);
  }

  Future<UserModel> updateLanguage(String language) async {
    final resp = await _client.dio.patch<Map<String, dynamic>>(
      '/auth/me',
      data: {'preferred_language': language},
    );
    return UserModel.fromJson(resp.data!);
  }

  Future<int> fetchWalletBalance() async {
    final resp = await _client.dio.get<Map<String, dynamic>>('/auth/wallet');
    return (resp.data!['wallet_credits'] as num).toInt();
  }

  Future<List<BirthProfileModel>> listBirthProfiles() async {
    final resp = await _client.dio.get<List<dynamic>>('/profiles');
    return resp.data!
        .map((e) => BirthProfileModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<BirthProfileModel> createBirthProfile({
    required String profileName,
    required String dob,
    required String tob,
    required String placeName,
    required double latitude,
    required double longitude,
    required double timezoneOffset,
    String? timezoneName,
    bool isPrimary = true,
  }) async {
    final resp = await _client.dio.post<Map<String, dynamic>>(
      '/profiles',
      data: {
        'profile_name': profileName,
        'dob': dob,
        'tob': tob,
        'place_name': placeName,
        'latitude': latitude,
        'longitude': longitude,
        'timezone_offset': timezoneOffset,
        if (timezoneName != null) 'timezone_name': timezoneName,
        'is_primary': isPrimary,
      },
    );
    return BirthProfileModel.fromJson(resp.data!);
  }

  Future<KundliReportModel> generateKundli({
    required String profileId,
    String? language,
    bool forceRegenerate = false,
  }) async {
    final resp = await _client.dio.post<Map<String, dynamic>>(
      '/kundli/generate',
      data: {
        'profile_id': profileId,
        if (language != null) 'language': language,
        'force_regenerate': forceRegenerate,
      },
    );
    return KundliReportModel.fromJson(resp.data!);
  }

  Future<File> downloadKundliBphsPdf({
    required String reportId,
    String chartStyle = 'north',
  }) async {
    final resp = await _client.dio.get<List<int>>(
      '/kundli/$reportId/pdf',
      queryParameters: {'chart_style': chartStyle},
      options: Options(responseType: ResponseType.bytes),
    );
    final dir = await getApplicationDocumentsDirectory();
    final file = File('${dir.path}/AstroAI_BPHS_Kundli_$reportId.pdf');
    await file.writeAsBytes(resp.data!, flush: true);
    return file;
  }

  Future<PalmistryReportModel> analyzePalm({
    required File imageFile,
    required String dominantHand,
    String? language,
  }) async {
    final formData = FormData.fromMap({
      'dominant_hand': dominantHand,
      if (language != null) 'language': language,
      'image': await MultipartFile.fromFile(
        imageFile.path,
        filename: imageFile.uri.pathSegments.last,
        contentType: DioMediaType('image', 'jpeg'),
      ),
    });

    final resp = await _client.dio.post<Map<String, dynamic>>(
      '/palmistry/analyze',
      data: formData,
    );
    return PalmistryReportModel.fromJson(resp.data!);
  }

  Future<NumerologyReportModel> generateNumerology({
    required String profileId,
    String gender = 'male',
    String? language,
    bool forceRegenerate = false,
  }) async {
    final resp = await _client.dio.post<Map<String, dynamic>>(
      '/numerology/generate',
      data: {
        'profile_id': profileId,
        'gender': gender,
        if (language != null) 'language': language,
        'force_regenerate': forceRegenerate,
      },
    );
    return NumerologyReportModel.fromJson(resp.data!);
  }

  Future<ChatSessionModel> createChatSession({
    required String reportType,
    String? kundliReportId,
    String? palmistryReportId,
    String? numerologyReportId,
    String? title,
    String? language,
  }) async {
    final resp = await _client.dio.post<Map<String, dynamic>>(
      '/chat/sessions',
      data: {
        'report_type': reportType,
        if (kundliReportId != null) 'kundli_report_id': kundliReportId,
        if (palmistryReportId != null) 'palmistry_report_id': palmistryReportId,
        if (numerologyReportId != null)
          'numerology_report_id': numerologyReportId,
        if (title != null) 'title': title,
        if (language != null) 'language': language,
      },
    );
    return ChatSessionModel.fromJson(resp.data!);
  }

  Stream<({String event, Map<String, dynamic> data})> streamChatAnswer({
    required String sessionId,
    required String content,
  }) {
    return _client.streamSsePost(
      '/chat/sessions/$sessionId/messages/stream',
      body: {'content': content},
    );
  }

  Future<List<CreditPackModel>> listCreditPacks() async {
    final resp = await _client.dio.get<List<dynamic>>('/payments/packs');
    return resp.data!
        .map((e) => CreditPackModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<Map<String, dynamic>> createRazorpayOrder({
    required String packId,
    String currency = 'INR',
  }) async {
    final resp = await _client.dio.post<Map<String, dynamic>>(
      '/payments/razorpay/order',
      data: {'pack_id': packId, 'currency': currency},
    );
    return resp.data!;
  }

  Future<int> verifyRazorpayPayment({
    required String orderId,
    required String paymentId,
    required String signature,
  }) async {
    final resp = await _client.dio.post<Map<String, dynamic>>(
      '/payments/razorpay/verify',
      data: {
        'razorpay_order_id': orderId,
        'razorpay_payment_id': paymentId,
        'razorpay_signature': signature,
      },
    );
    return (resp.data!['wallet_credits'] as num).toInt();
  }
}

final astroRepositoryProvider = Provider<AstroRepository>(
  (ref) => AstroRepository(ref.watch(apiClientProvider)),
);

class AuthStateNotifier extends StateNotifier<AsyncValue<UserModel?>> {
  AuthStateNotifier(this._repo, this._tokenStorage)
      : super(const AsyncValue.loading()) {
    restoreSession();
  }

  final AstroRepository _repo;
  final TokenStorage _tokenStorage;

  Future<void> restoreSession() async {
    final token = await _tokenStorage.getAccessToken();
    if (token == null || token.isEmpty) {
      state = const AsyncValue.data(null);
      return;
    }
    try {
      final user = await _repo.fetchMe();
      state = AsyncValue.data(user);
    } catch (_) {
      state = const AsyncValue.data(null);
    }
  }

  Future<void> login(String identifier, String password) async {
    state = const AsyncValue.loading();
    state = await AsyncValue.guard(
      () => _repo.login(identifier: identifier, password: password),
    );
  }

  Future<void> register({
    String? email,
    String? phone,
    required String password,
    required String fullName,
    String preferredLanguage = 'en',
  }) async {
    state = const AsyncValue.loading();
    state = await AsyncValue.guard(
      () => _repo.register(
        email: email,
        phone: phone,
        password: password,
        fullName: fullName,
        preferredLanguage: preferredLanguage,
      ),
    );
  }

  Future<void> setLanguage(String language) async {
    final updated = await _repo.updateLanguage(language);
    state = AsyncValue.data(updated);
  }

  void updateWalletCredits(int credits) {
    final current = state.valueOrNull;
    if (current != null) {
      state = AsyncValue.data(current.copyWith(walletCredits: credits));
    }
  }

  Future<void> logout() async {
    await _tokenStorage.clear();
    state = const AsyncValue.data(null);
  }
}

final authStateProvider =
    StateNotifierProvider<AuthStateNotifier, AsyncValue<UserModel?>>(
  (ref) => AuthStateNotifier(
    ref.watch(astroRepositoryProvider),
    ref.watch(tokenStorageProvider),
  ),
);

final activeProfileProvider = StateProvider<BirthProfileModel?>((ref) => null);
