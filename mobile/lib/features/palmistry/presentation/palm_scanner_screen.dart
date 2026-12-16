import 'dart:io';

import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:flutter_image_compress/flutter_image_compress.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:image_picker/image_picker.dart';
import 'package:path_provider/path_provider.dart';

import '../../../core/theme/astro_theme.dart';
import '../../astro_repository.dart';
import '../../chat/presentation/astro_chat_screen.dart';
import '../domain/palmistry_models.dart';

const String _palmOutlineSvg = '''
<svg viewBox="0 0 260 360" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M84 335 C72 295 66 250 66 205 L54 152 C51 139 67 132 74 146 L90 184 L88 86 C88 71 107 71 107 86 L112 162 L121 56 C122 40 142 40 142 56 L142 158 L158 72 C161 57 180 60 177 75 L165 166 L186 112 C192 98 209 105 204 120 L184 205 C182 252 174 295 162 335 Z"
    stroke="#D4AF37" stroke-width="2.5" stroke-dasharray="7 5" fill="#D4AF37" fill-opacity="0.06"/>
  <path d="M98 212 C122 204 152 210 170 226" stroke="#F3D98B" stroke-width="1.6" stroke-opacity="0.6"/>
  <path d="M96 238 C124 236 148 248 164 268" stroke="#F3D98B" stroke-width="1.6" stroke-opacity="0.6"/>
  <path d="M104 222 C112 256 122 288 134 318" stroke="#F3D98B" stroke-width="1.6" stroke-opacity="0.6"/>
</svg>
''';

class PalmScannerScreen extends ConsumerStatefulWidget {
  const PalmScannerScreen({super.key});

  @override
  ConsumerState<PalmScannerScreen> createState() => _PalmScannerScreenState();
}

class _PalmScannerScreenState extends ConsumerState<PalmScannerScreen> {
  CameraController? _cameraController;
  bool _cameraReady = false;
  bool _flashOn = false;
  bool _isAnalyzing = false;
  String _dominantHand = 'right';
  PalmistryReportModel? _report;
  String? _error;

  @override
  void initState() {
    super.initState();
    _initCamera();
  }

  Future<void> _initCamera() async {
    try {
      final cameras = await availableCameras();
      if (cameras.isEmpty) return;
      final backCam = cameras.firstWhere(
        (c) => c.lensDirection == CameraLensDirection.back,
        orElse: () => cameras.first,
      );
      final controller = CameraController(
        backCam,
        ResolutionPreset.high,
        enableAudio: false,
      );
      await controller.initialize();
      if (!mounted) {
        await controller.dispose();
        return;
      }
      setState(() {
        _cameraController = controller;
        _cameraReady = true;
      });
    } catch (e) {
      if (mounted) setState(() => _error = 'Camera unavailable: $e');
    }
  }

  @override
  void dispose() {
    _cameraController?.dispose();
    super.dispose();
  }

  Future<void> _toggleFlash() async {
    final controller = _cameraController;
    if (controller == null || !controller.value.isInitialized) return;
    final nextFlash = !_flashOn;
    await controller.setFlashMode(nextFlash ? FlashMode.torch : FlashMode.off);
    if (mounted) setState(() => _flashOn = nextFlash);
  }

  Future<File> _compressImage(String inputPath) async {
    final dir = await getTemporaryDirectory();
    final targetPath =
        '${dir.path}/palm_${DateTime.now().millisecondsSinceEpoch}.jpg';
    final compressed = await FlutterImageCompress.compressAndGetFile(
      inputPath,
      targetPath,
      quality: 84,
      minWidth: 1080,
      minHeight: 1440,
      format: CompressFormat.jpeg,
    );
    return File(compressed?.path ?? inputPath);
  }

  Future<void> _captureAndAnalyze() async {
    final controller = _cameraController;
    if (controller == null || !controller.value.isInitialized || _isAnalyzing) {
      return;
    }
    setState(() {
      _isAnalyzing = true;
      _error = null;
    });
    try {
      final shot = await controller.takePicture();
      final compressed = await _compressImage(shot.path);
      await _uploadPalm(compressed);
    } catch (e) {
      if (mounted) setState(() => _error = 'Capture failed: $e');
    } finally {
      if (mounted) setState(() => _isAnalyzing = false);
    }
  }

  Future<void> _pickFromGallery() async {
    if (_isAnalyzing) return;
    final picker = ImagePicker();
    final picked = await picker.pickImage(source: ImageSource.gallery);
    if (picked == null) return;
    setState(() {
      _isAnalyzing = true;
      _error = null;
    });
    try {
      final compressed = await _compressImage(picked.path);
      await _uploadPalm(compressed);
    } catch (e) {
      if (mounted) setState(() => _error = 'Upload failed: $e');
    } finally {
      if (mounted) setState(() => _isAnalyzing = false);
    }
  }

  Future<void> _uploadPalm(File file) async {
    final report = await ref.read(astroRepositoryProvider).analyzePalm(
          imageFile: file,
          dominantHand: _dominantHand,
        );
    if (mounted) setState(() => _report = report);
  }

  Future<void> _openPalmChat() async {
    final report = _report;
    if (report == null) return;
    final session = await ref.read(astroRepositoryProvider).createChatSession(
          reportType: 'palmistry',
          palmistryReportId: report.id,
          title: 'Palmistry Consultation',
          language: report.language,
        );
    if (!mounted) return;
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => AstroChatScreen(session: session),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final report = _report;
    if (report != null) {
      return _buildReadingResult(report);
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('Smart Palm Scanner'),
        actions: [
          IconButton(
            icon: Icon(_flashOn ? Icons.flash_on : Icons.flash_off),
            color: _flashOn ? AstroColors.gold : AstroColors.starlight,
            onPressed: _toggleFlash,
          ),
          IconButton(
            icon: const Icon(Icons.photo_library_outlined),
            onPressed: _pickFromGallery,
          ),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            child: CosmicGlassCard(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
              child: Row(
                children: [
                  const Icon(Icons.tips_and_updates, color: AstroColors.gold, size: 20),
                  const SizedBox(width: 10),
                  const Expanded(
                    child: Text(
                      'Align your open palm inside the gold outline under bright, even light.',
                      style: TextStyle(fontSize: 12.5),
                    ),
                  ),
                  SegmentedButton<String>(
                    segments: const [
                      ButtonSegment(value: 'left', label: Text('L')),
                      ButtonSegment(value: 'right', label: Text('R')),
                    ],
                    selected: {_dominantHand},
                    onSelectionChanged: (s) => setState(() => _dominantHand = s.first),
                  ),
                ],
              ),
            ),
          ),
          Expanded(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: ClipRRect(
                borderRadius: BorderRadius.circular(22),
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    if (_cameraReady && _cameraController != null)
                      CameraPreview(_cameraController!)
                    else
                      Container(
                        color: AstroColors.deepIndigo,
                        alignment: Alignment.center,
                        child: Text(
                          _error ?? 'Initializing camera...',
                          textAlign: TextAlign.center,
                        ),
                      ),
                    Center(
                      child: Transform.flip(
                        flipX: _dominantHand == 'left',
                        child: SizedBox(
                          width: 260,
                          height: 360,
                          child: SvgPicture.string(_palmOutlineSvg),
                        ),
                      ),
                    ),
                    if (_isAnalyzing)
                      Container(
                        color: AstroColors.obsidian.withValues(alpha: 0.75),
                        child: const Column(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            CircularProgressIndicator(color: AstroColors.gold),
                            SizedBox(height: 14),
                            Text('Running Gemini Vision Quality Gate & Reading...'),
                          ],
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 0, 20, 20),
            child: ElevatedButton.icon(
              onPressed: _isAnalyzing || !_cameraReady ? null : _captureAndAnalyze,
              icon: const Icon(Icons.camera_alt_outlined),
              label: const Text('Scan Palm'),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildReadingResult(PalmistryReportModel report) {
    final reading = report.aiReading;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Palmistry Reading'),
        actions: [
          if (reading.isValidPalm)
            IconButton(
              icon: const Icon(Icons.chat_bubble_outline, color: AstroColors.gold),
              onPressed: _openPalmChat,
            ),
          IconButton(
            icon: const Icon(Icons.camera_alt_outlined),
            onPressed: () => setState(() => _report = null),
          ),
        ],
      ),
      body: !reading.isValidPalm
          ? Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: CosmicGlassCard(
                  borderColor: AstroColors.crimsonAlert,
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Icon(
                        Icons.warning_amber_rounded,
                        color: AstroColors.crimsonAlert,
                        size: 48,
                      ),
                      const SizedBox(height: 12),
                      Text(
                        'Palm Photo Quality Check Failed',
                        style: Theme.of(context).textTheme.headlineSmall,
                        textAlign: TextAlign.center,
                      ),
                      const SizedBox(height: 8),
                      Text(
                        reading.rejectionReason ??
                            'Image was blurry or did not clearly show a palm.',
                        textAlign: TextAlign.center,
                      ),
                      const SizedBox(height: 18),
                      ElevatedButton(
                        onPressed: () => setState(() => _report = null),
                        child: const Text('Retake Photo'),
                      ),
                    ],
                  ),
                ),
              ),
            )
          : ListView(
              padding: const EdgeInsets.all(16),
              children: [
                CosmicGlassCard(
                  borderColor: AstroColors.gold,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '${reading.handElementType} Hand (${report.dominantHand.toUpperCase()}) • Quality ${(reading.imageQualityScore * 100).toStringAsFixed(0)}%',
                        style: const TextStyle(
                          color: AstroColors.goldSoft,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 8),
                      if (reading.overallSummary != null) Text(reading.overallSummary!),
                    ],
                  ),
                ),
                const SizedBox(height: 14),
                Text('Major & Minor Lines', style: Theme.of(context).textTheme.headlineSmall),
                const SizedBox(height: 8),
                ...[...reading.majorLines, ...reading.minorLines].map(
                  (line) => Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: CosmicGlassCard(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            '${line.lineName} (${line.visibility})',
                            style: const TextStyle(
                              color: AstroColors.goldSoft,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(line.shapeAndLength, style: Theme.of(context).textTheme.bodySmall),
                          const SizedBox(height: 6),
                          Text(line.interpretation),
                        ],
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 10),
                Text('8 Palmar Mounts', style: Theme.of(context).textTheme.headlineSmall),
                const SizedBox(height: 8),
                ...reading.mounts.map(
                  (mount) => Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: CosmicGlassCard(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Mount of ${mount.mountName} • ${mount.prominence}',
                            style: const TextStyle(
                              color: AstroColors.goldSoft,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(mount.specialMarkings, style: Theme.of(context).textTheme.bodySmall),
                          const SizedBox(height: 6),
                          Text(mount.interpretation),
                        ],
                      ),
                    ),
                  ),
                ),
              ],
            ),
    );
  }
}
