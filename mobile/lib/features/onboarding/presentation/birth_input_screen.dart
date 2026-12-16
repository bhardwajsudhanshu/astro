import 'dart:async';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';

import '../../../core/config/app_config.dart';
import '../../../core/theme/astro_theme.dart';
import '../../astro_repository.dart';

class _PlacePrediction {
  const _PlacePrediction({
    required this.placeId,
    required this.description,
  });

  final String placeId;
  final String description;
}

class BirthInputScreen extends ConsumerStatefulWidget {
  const BirthInputScreen({super.key, this.onSaved});

  final VoidCallback? onSaved;

  @override
  ConsumerState<BirthInputScreen> createState() => _BirthInputScreenState();
}

class _BirthInputScreenState extends ConsumerState<BirthInputScreen> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _placeController = TextEditingController();
  final _latController = TextEditingController(text: '28.6139');
  final _lonController = TextEditingController(text: '77.2090');
  final _tzController = TextEditingController(text: '5.5');
  final _placesDio = Dio();

  DateTime _selectedDate = DateTime(1995, 8, 15);
  TimeOfDay _selectedTime = const TimeOfDay(hour: 9, minute: 30);
  String? _resolvedTimezoneName = 'Asia/Kolkata';
  bool _isPrimary = true;
  bool _isSubmitting = false;
  bool _isResolvingPlace = false;
  bool _showManualCoords = false;
  Timer? _debounce;
  List<_PlacePrediction> _predictions = [];

  @override
  void dispose() {
    _debounce?.cancel();
    _nameController.dispose();
    _placeController.dispose();
    _latController.dispose();
    _lonController.dispose();
    _tzController.dispose();
    super.dispose();
  }

  void _onPlaceQueryChanged(String query) {
    _debounce?.cancel();
    if (query.trim().length < 3 || AppConfig.googlePlacesApiKey.isEmpty) {
      setState(() => _predictions = []);
      return;
    }
    _debounce = Timer(const Duration(milliseconds: 350), () async {
      try {
        final resp = await _placesDio.get<Map<String, dynamic>>(
          'https://maps.googleapis.com/maps/api/place/autocomplete/json',
          queryParameters: {
            'input': query.trim(),
            'types': '(cities)',
            'key': AppConfig.googlePlacesApiKey,
          },
        );
        final rawList = (resp.data?['predictions'] as List<dynamic>?) ?? [];
        if (!mounted) return;
        setState(() {
          _predictions = rawList
              .map(
                (p) => _PlacePrediction(
                  placeId: p['place_id'] as String,
                  description: p['description'] as String,
                ),
              )
              .toList();
        });
      } catch (_) {
        if (mounted) setState(() => _predictions = []);
      }
    });
  }

  Future<void> _selectPlace(_PlacePrediction prediction) async {
    setState(() {
      _placeController.text = prediction.description;
      _predictions = [];
      _isResolvingPlace = true;
    });

    try {
      final detailResp = await _placesDio.get<Map<String, dynamic>>(
        'https://maps.googleapis.com/maps/api/place/details/json',
        queryParameters: {
          'place_id': prediction.placeId,
          'fields': 'geometry/location,formatted_address',
          'key': AppConfig.googlePlacesApiKey,
        },
      );
      final location = detailResp.data?['result']?['geometry']?['location']
          as Map<String, dynamic>?;
      if (location == null) {
        throw Exception('Place coordinates unavailable');
      }
      final lat = (location['lat'] as num).toDouble();
      final lng = (location['lng'] as num).toDouble();

      // Resolve historical UTC offset for the exact birth date/time
      final localBirthDt = DateTime(
        _selectedDate.year,
        _selectedDate.month,
        _selectedDate.day,
        _selectedTime.hour,
        _selectedTime.minute,
      );
      final timestampSec = localBirthDt.millisecondsSinceEpoch ~/ 1000;

      final tzResp = await _placesDio.get<Map<String, dynamic>>(
        'https://maps.googleapis.com/maps/api/timezone/json',
        queryParameters: {
          'location': '$lat,$lng',
          'timestamp': timestampSec,
          'key': AppConfig.googlePlacesApiKey,
        },
      );

      final rawOffset = (tzResp.data?['rawOffset'] as num?)?.toDouble() ?? 0.0;
      final dstOffset = (tzResp.data?['dstOffset'] as num?)?.toDouble() ?? 0.0;
      final tzHours = (rawOffset + dstOffset) / 3600.0;
      final tzId = tzResp.data?['timeZoneId'] as String?;

      if (!mounted) return;
      setState(() {
        _latController.text = lat.toStringAsFixed(6);
        _lonController.text = lng.toStringAsFixed(6);
        _tzController.text = tzHours.toStringAsFixed(2);
        _resolvedTimezoneName = tzId;
      });
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Could not auto-resolve coordinates: $e'),
          backgroundColor: AstroColors.crimsonAlert,
        ),
      );
      setState(() => _showManualCoords = true);
    } finally {
      if (mounted) setState(() => _isResolvingPlace = false);
    }
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _isSubmitting = true);

    try {
      final dobStr = DateFormat('yyyy-MM-dd').format(_selectedDate);
      final tobStr =
          '${_selectedTime.hour.toString().padLeft(2, '0')}:${_selectedTime.minute.toString().padLeft(2, '0')}:00';

      final created = await ref.read(astroRepositoryProvider).createBirthProfile(
            profileName: _nameController.text.trim(),
            dob: dobStr,
            tob: tobStr,
            placeName: _placeController.text.trim(),
            latitude: double.parse(_latController.text.trim()),
            longitude: double.parse(_lonController.text.trim()),
            timezoneOffset: double.parse(_tzController.text.trim()),
            timezoneName: _resolvedTimezoneName,
            isPrimary: _isPrimary,
          );

      ref.read(activeProfileProvider.notifier).state = created;
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Birth chart profile saved!'),
          backgroundColor: AstroColors.nebulaTeal,
        ),
      );
      widget.onSaved?.call();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Failed to save profile: $e'),
          backgroundColor: AstroColors.crimsonAlert,
        ),
      );
    } finally {
      if (mounted) setState(() => _isSubmitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final user = ref.watch(authStateProvider).valueOrNull;
    final currentLang = user?.preferredLanguage ?? 'en';

    return Scaffold(
      appBar: AppBar(
        title: const Text('Birth Chart Details'),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: ActionChip(
              backgroundColor: AstroColors.cardSurface,
              side: const BorderSide(color: AstroColors.gold),
              label: Text(
                currentLang == 'hi' ? 'हिन्दी' : 'EN',
                style: const TextStyle(
                  color: AstroColors.goldSoft,
                  fontWeight: FontWeight.w700,
                ),
              ),
              onPressed: () {
                final next = currentLang == 'en' ? 'hi' : 'en';
                ref.read(authStateProvider.notifier).setLanguage(next);
              },
            ),
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Form(
          key: _formKey,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              CosmicGlassCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Cosmic Natal Profile',
                      style: Theme.of(context).textTheme.headlineSmall,
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'Exact Swiss Ephemeris Sidereal Lahiri positions require precise birth time and coordinates.',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                    const SizedBox(height: 18),
                    TextFormField(
                      controller: _nameController,
                      decoration: const InputDecoration(
                        labelText: 'Full Name (used for Numerology & Kundli)',
                        prefixIcon: Icon(Icons.person_outline),
                      ),
                      validator: (v) =>
                          (v == null || v.trim().length < 2) ? 'Enter full name' : null,
                    ),
                    const SizedBox(height: 14),
                    Row(
                      children: [
                        Expanded(
                          child: InkWell(
                            onTap: () async {
                              final picked = await showDatePicker(
                                context: context,
                                initialDate: _selectedDate,
                                firstDate: DateTime(1900),
                                lastDate: DateTime.now(),
                              );
                              if (picked != null) {
                                setState(() => _selectedDate = picked);
                              }
                            },
                            child: InputDecorator(
                              decoration: const InputDecoration(
                                labelText: 'Date of Birth',
                                prefixIcon: Icon(Icons.calendar_today_outlined),
                              ),
                              child: Text(
                                DateFormat('dd MMM yyyy').format(_selectedDate),
                              ),
                            ),
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: InkWell(
                            onTap: () async {
                              final picked = await showTimePicker(
                                context: context,
                                initialTime: _selectedTime,
                              );
                              if (picked != null) {
                                setState(() => _selectedTime = picked);
                              }
                            },
                            child: InputDecorator(
                              decoration: const InputDecoration(
                                labelText: 'Time of Birth',
                                prefixIcon: Icon(Icons.access_time_outlined),
                              ),
                              child: Text(_selectedTime.format(context)),
                            ),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 14),
                    TextFormField(
                      controller: _placeController,
                      onChanged: _onPlaceQueryChanged,
                      decoration: InputDecoration(
                        labelText: 'Birth City / Place',
                        hintText: 'Start typing city name...',
                        prefixIcon: const Icon(Icons.location_on_outlined),
                        suffixIcon: _isResolvingPlace
                            ? const Padding(
                                padding: EdgeInsets.all(12),
                                child: SizedBox(
                                  width: 18,
                                  height: 18,
                                  child: CircularProgressIndicator(strokeWidth: 2),
                                ),
                              )
                            : null,
                      ),
                      validator: (v) =>
                          (v == null || v.trim().length < 2) ? 'Enter birth place' : null,
                    ),
                    if (_predictions.isNotEmpty)
                      Container(
                        margin: const EdgeInsets.only(top: 8),
                        decoration: BoxDecoration(
                          color: AstroColors.obsidian,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(color: AstroColors.borderGlow),
                        ),
                        child: ListView.separated(
                          shrinkWrap: true,
                          physics: const NeverScrollableScrollPhysics(),
                          itemCount: _predictions.length,
                          separatorBuilder: (_, __) => const Divider(height: 1),
                          itemBuilder: (context, index) {
                            final item = _predictions[index];
                            return ListTile(
                              dense: true,
                              leading: const Icon(
                                Icons.place,
                                color: AstroColors.gold,
                                size: 18,
                              ),
                              title: Text(
                                item.description,
                                style: const TextStyle(fontSize: 13),
                              ),
                              onTap: () => _selectPlace(item),
                            );
                          },
                        ),
                      ),
                    const SizedBox(height: 10),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          'Lat: ${_latController.text}, Lon: ${_lonController.text} (UTC${double.tryParse(_tzController.text) != null && double.parse(_tzController.text) >= 0 ? '+' : ''}${_tzController.text})',
                          style: Theme.of(context).textTheme.bodySmall?.copyWith(
                                color: AstroColors.goldSoft,
                              ),
                        ),
                        TextButton(
                          onPressed: () =>
                              setState(() => _showManualCoords = !_showManualCoords),
                          child: Text(_showManualCoords ? 'Hide' : 'Edit Coords'),
                        ),
                      ],
                    ),
                    if (_showManualCoords) ...[
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          Expanded(
                            child: TextFormField(
                              controller: _latController,
                              keyboardType: const TextInputType.numberWithOptions(
                                decimal: true,
                                signed: true,
                              ),
                              decoration: const InputDecoration(labelText: 'Latitude'),
                            ),
                          ),
                          const SizedBox(width: 8),
                          Expanded(
                            child: TextFormField(
                              controller: _lonController,
                              keyboardType: const TextInputType.numberWithOptions(
                                decimal: true,
                                signed: true,
                              ),
                              decoration: const InputDecoration(labelText: 'Longitude'),
                            ),
                          ),
                          const SizedBox(width: 8),
                          Expanded(
                            child: TextFormField(
                              controller: _tzController,
                              keyboardType: const TextInputType.numberWithOptions(
                                decimal: true,
                                signed: true,
                              ),
                              decoration: const InputDecoration(labelText: 'TZ (hrs)'),
                            ),
                          ),
                        ],
                      ),
                    ],
                    SwitchListTile(
                      contentPadding: EdgeInsets.zero,
                      activeThumbColor: AstroColors.gold,
                      title: const Text('Set as Primary Chart'),
                      value: _isPrimary,
                      onChanged: (val) => setState(() => _isPrimary = val),
                    ),
                    const SizedBox(height: 12),
                    ElevatedButton.icon(
                      onPressed: _isSubmitting ? null : _submit,
                      icon: _isSubmitting
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: AstroColors.obsidian,
                              ),
                            )
                          : const Icon(Icons.auto_awesome),
                      label: Text(
                        _isSubmitting ? 'Saving Profile...' : 'Save & Generate Chart',
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
