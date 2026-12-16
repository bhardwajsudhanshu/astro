import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/astro_theme.dart';
import '../../astro_repository.dart';
import '../../chat/presentation/astro_chat_screen.dart';
import '../domain/numerology_models.dart';

class LoShuGridScreen extends ConsumerStatefulWidget {
  const LoShuGridScreen({super.key});

  @override
  ConsumerState<LoShuGridScreen> createState() => _LoShuGridScreenState();
}

class _LoShuGridScreenState extends ConsumerState<LoShuGridScreen> {
  NumerologyReportModel? _report;
  bool _isLoading = false;
  String? _error;
  LoShuPlaneModel? _highlightedPlane;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadNumerology());
  }

  Future<void> _loadNumerology({bool forceRegenerate = false}) async {
    final profile = ref.read(activeProfileProvider);
    if (profile == null) return;
    setState(() {
      _isLoading = true;
      _error = null;
    });
    try {
      final user = ref.read(authStateProvider).valueOrNull;
      final report = await ref.read(astroRepositoryProvider).generateNumerology(
            profileId: profile.id,
            gender: user?.gender ?? 'male',
            forceRegenerate: forceRegenerate,
          );
      if (mounted) {
        setState(() {
          _report = report;
          _highlightedPlane = report.rawNumbers.planes.firstWhere(
            (p) => p.isActive,
            orElse: () => report.rawNumbers.planes.first,
          );
        });
      }
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  Future<void> _openNumerologyChat() async {
    final report = _report;
    if (report == null) return;
    final session = await ref.read(astroRepositoryProvider).createChatSession(
          reportType: 'numerology',
          numerologyReportId: report.id,
          title: 'Lo Shu & Numerology Consultation',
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
    final profile = ref.watch(activeProfileProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Lo Shu Grid & Numerology'),
        actions: [
          if (_report != null)
            IconButton(
              icon: const Icon(Icons.chat_bubble_outline, color: AstroColors.gold),
              onPressed: _openNumerologyChat,
            ),
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: _isLoading ? null : () => _loadNumerology(forceRegenerate: true),
          ),
        ],
      ),
      body: profile == null
          ? const Center(child: Text('Create or select a Birth Profile first.'))
          : _isLoading
              ? const Center(child: CircularProgressIndicator(color: AstroColors.gold))
              : _error != null
                  ? Center(child: Text(_error!))
                  : _report == null
                      ? const SizedBox.shrink()
                      : _buildContent(_report!),
    );
  }

  Widget _buildContent(NumerologyReportModel report) {
    final raw = report.rawNumbers;
    final ai = report.aiReading;
    final highlightedNums = _highlightedPlane?.numbers.toSet() ?? <int>{};

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Wrap(
          spacing: 10,
          runSpacing: 10,
          children: [
            _statPill('Mulank', '${raw.mulank}'),
            _statPill('Bhagyank', '${raw.bhagyank}'),
            _statPill('Kua', '${raw.kuaNumber}'),
            _statPill('Life Path', '${raw.lifePathNumber}'),
            _statPill('Chaldean', '${raw.chaldeanCompoundNumber}/${raw.chaldeanNameNumber}'),
            _statPill('Personal Year', '${raw.personalYear}'),
          ],
        ),
        const SizedBox(height: 18),
        CosmicGlassCard(
          child: Column(
            children: [
              const Text(
                '3×3 Vedic Lo Shu Matrix',
                style: TextStyle(
                  color: AstroColors.goldSoft,
                  fontWeight: FontWeight.w700,
                  fontSize: 16,
                ),
              ),
              const SizedBox(height: 14),
              GridView.builder(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                  crossAxisCount: 3,
                  mainAxisSpacing: 10,
                  crossAxisSpacing: 10,
                ),
                itemCount: 9,
                itemBuilder: (context, index) {
                  final r = index ~/ 3;
                  final c = index % 3;
                  final numVal = raw.loshuMatrix[r][c];
                  final cell = raw.loshuCells['$numVal'];
                  final isPresent = cell?.isPresent ?? false;
                  final isHighlighted = highlightedNums.contains(numVal);

                  return AnimatedContainer(
                    duration: const Duration(milliseconds: 220),
                    decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(14),
                      color: isPresent
                          ? AstroColors.gold.withValues(alpha: isHighlighted ? 0.24 : 0.12)
                          : AstroColors.obsidian.withValues(alpha: 0.7),
                      border: Border.all(
                        color: isHighlighted
                            ? AstroColors.gold
                            : isPresent
                                ? AstroColors.gold.withValues(alpha: 0.45)
                                : AstroColors.mutedSlate.withValues(alpha: 0.25),
                        width: isHighlighted ? 2.0 : 1.0,
                      ),
                    ),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Text(
                          isPresent ? List.filled(cell!.count, '$numVal').join() : '—',
                          style: TextStyle(
                            fontSize: 20,
                            fontWeight: FontWeight.w800,
                            color: isPresent
                                ? AstroColors.goldSoft
                                : AstroColors.mutedSlate.withValues(alpha: 0.4),
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          '#$numVal • ${cell?.planetRuler ?? ''}',
                          style: Theme.of(context).textTheme.bodySmall?.copyWith(fontSize: 11),
                        ),
                      ],
                    ),
                  );
                },
              ),
              const SizedBox(height: 14),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: raw.planes.map((plane) {
                  final selected = _highlightedPlane?.code == plane.code;
                  return FilterChip(
                    selected: selected,
                    selectedColor: AstroColors.gold.withValues(alpha: 0.25),
                    checkmarkColor: AstroColors.gold,
                    side: BorderSide(
                      color: plane.isActive
                          ? AstroColors.nebulaTeal
                          : AstroColors.borderGlow,
                    ),
                    label: Text(
                      '${plane.name} ${plane.numbers.join("-")}${plane.isActive ? " ★" : ""}',
                      style: const TextStyle(fontSize: 11.5),
                    ),
                    onSelected: (_) => setState(() => _highlightedPlane = plane),
                  );
                }).toList(),
              ),
            ],
          ),
        ),
        const SizedBox(height: 14),
        CosmicGlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Core Numbers & Name Vibration',
                style: TextStyle(color: AstroColors.goldSoft, fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 8),
              Text(ai.coreNumberSynthesis),
              const SizedBox(height: 10),
              Text(ai.nameVibrationAnalysis),
            ],
          ),
        ),
        const SizedBox(height: 12),
        ...ai.loshuPlaneInsights.map(
          (insight) => Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Card(
              color: AstroColors.cardSurface.withValues(alpha: 0.85),
              child: ExpansionTile(
                title: Text(insight.planeName),
                subtitle: Text(insight.statusSummary),
                children: [
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 0, 16, 14),
                    child: Text(insight.practicalAdvice),
                  ),
                ],
              ),
            ),
          ),
        ),
        CosmicGlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Personal Year ${raw.personalYear} Forecast',
                style: const TextStyle(color: AstroColors.goldSoft, fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 8),
              Text(ai.personalYearForecast),
              if (ai.missingNumberRemedies.isNotEmpty) ...[
                const SizedBox(height: 14),
                const Text(
                  'Missing Number Remedies',
                  style: TextStyle(color: AstroColors.goldSoft, fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 6),
                ...ai.missingNumberRemedies.map(
                  (r) => Padding(
                    padding: const EdgeInsets.only(bottom: 6),
                    child: Text('• ${r.title}: ${r.instruction}'),
                  ),
                ),
              ],
            ],
          ),
        ),
      ],
    );
  }

  Widget _statPill(String label, String value) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      decoration: BoxDecoration(
        color: AstroColors.cardSurface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AstroColors.borderGlow),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(label, style: const TextStyle(fontSize: 11, color: AstroColors.mutedSlate)),
          const SizedBox(height: 2),
          Text(
            value,
            style: const TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w700,
              color: AstroColors.goldSoft,
            ),
          ),
        ],
      ),
    );
  }
}
