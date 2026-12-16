import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/astro_theme.dart';
import '../../astro_repository.dart';
import '../../chat/presentation/astro_chat_screen.dart';
import '../domain/kundli_models.dart';
import 'widgets/kundli_chart_painter.dart';

class KundliScreen extends ConsumerStatefulWidget {
  const KundliScreen({super.key});

  @override
  ConsumerState<KundliScreen> createState() => _KundliScreenState();
}

class _KundliScreenState extends ConsumerState<KundliScreen>
    with SingleTickerProviderStateMixin {
  late final TabController _tabController;
  KundliChartStyle _chartStyle = KundliChartStyle.northIndian;
  String _selectedChartType = 'D1';
  KundliReportModel? _report;
  bool _isLoading = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 4, vsync: this);
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadKundli());
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  Future<void> _loadKundli({bool forceRegenerate = false}) async {
    final profile = ref.read(activeProfileProvider);
    if (profile == null) return;
    setState(() {
      _isLoading = true;
      _error = null;
    });
    try {
      final report = await ref.read(astroRepositoryProvider).generateKundli(
            profileId: profile.id,
            forceRegenerate: forceRegenerate,
          );
      if (mounted) setState(() => _report = report);
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  ChartData _resolveChart(RawKundliData raw) {
    switch (_selectedChartType) {
      case 'D9':
        return raw.d9Chart;
      case 'BHAVA_CHALIT':
        return raw.bhavaChalitChart;
      default:
        return raw.d1Chart;
    }
  }

  Future<void> _openChatAboutKundli() async {
    final report = _report;
    if (report == null) return;
    final session = await ref.read(astroRepositoryProvider).createChatSession(
          reportType: 'kundli',
          kundliReportId: report.id,
          title: 'Kundli Consultation',
          language: report.language,
        );
    if (!mounted) return;
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => AstroChatScreen(session: session),
      ),
    );
  }

  Future<void> _downloadBphsPdf() async {
    final report = _report;
    if (report == null) return;
    final style =
        _chartStyle == KundliChartStyle.northIndian ? 'north' : 'south';
    try {
      final file = await ref.read(astroRepositoryProvider).downloadKundliBphsPdf(
            reportId: report.id,
            chartStyle: style,
          );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Saved Complete BPHS PDF: ${file.path}'),
          backgroundColor: AstroColors.nebulaTeal,
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('PDF download failed: $e'),
          backgroundColor: AstroColors.crimsonAlert,
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final profile = ref.watch(activeProfileProvider);

    return Scaffold(
      appBar: AppBar(
        title: Text(profile?.profileName ?? 'Vedic Kundli'),
        actions: [
          if (_report != null) ...[
            IconButton(
              icon: const Icon(Icons.picture_as_pdf_outlined, color: AstroColors.gold),
              tooltip: 'Download Complete BPHS PDF',
              onPressed: _downloadBphsPdf,
            ),
            IconButton(
              icon: const Icon(Icons.chat_bubble_outline, color: AstroColors.gold),
              tooltip: 'Ask AI Astrologer',
              onPressed: _openChatAboutKundli,
            ),
          ],
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: _isLoading ? null : () => _loadKundli(forceRegenerate: true),
          ),
        ],
        bottom: TabBar(
          controller: _tabController,
          isScrollable: true,
          indicatorColor: AstroColors.gold,
          labelColor: AstroColors.goldSoft,
          unselectedLabelColor: AstroColors.mutedSlate,
          tabs: const [
            Tab(text: 'Chart'),
            Tab(text: 'Planets'),
            Tab(text: 'Dasha'),
            Tab(text: 'AI Predictions'),
          ],
        ),
      ),
      body: _buildBody(profile == null),
    );
  }

  Widget _buildBody(bool missingProfile) {
    if (missingProfile) {
      return const Center(
        child: Text('Please create or select a Birth Profile first.'),
      );
    }
    if (_isLoading) {
      return const Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            CircularProgressIndicator(color: AstroColors.gold),
            SizedBox(height: 14),
            Text('Computing Lahiri Ephemeris & Jyotish synthesis...'),
          ],
        ),
      );
    }
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text(_error!, style: const TextStyle(color: AstroColors.crimsonAlert)),
        ),
      );
    }
    final report = _report;
    if (report == null) return const SizedBox.shrink();

    return TabBarView(
      controller: _tabController,
      children: [
        _buildChartTab(report.rawAstronomical),
        _buildPlanetsTab(report.rawAstronomical),
        _buildDashaTab(report.rawAstronomical.vimshottariDasha),
        _buildPredictionsTab(report.aiInterpretation, report.rawAstronomical.yogas),
      ],
    );
  }

  Widget _buildChartTab(RawKundliData raw) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              SegmentedButton<KundliChartStyle>(
                segments: const [
                  ButtonSegment(
                    value: KundliChartStyle.northIndian,
                    label: Text('North'),
                  ),
                  ButtonSegment(
                    value: KundliChartStyle.southIndian,
                    label: Text('South'),
                  ),
                ],
                selected: {_chartStyle},
                onSelectionChanged: (sel) => setState(() => _chartStyle = sel.first),
              ),
              DropdownButton<String>(
                value: _selectedChartType,
                dropdownColor: AstroColors.deepIndigo,
                items: const [
                  DropdownMenuItem(value: 'D1', child: Text('D1 Rashi')),
                  DropdownMenuItem(value: 'D9', child: Text('D9 Navamsa')),
                  DropdownMenuItem(value: 'BHAVA_CHALIT', child: Text('Bhava Chalit')),
                ],
                onChanged: (v) {
                  if (v != null) setState(() => _selectedChartType = v);
                },
              ),
            ],
          ),
          const SizedBox(height: 18),
          Center(
            child: KundliChartWidget(
              chart: _resolveChart(raw),
              style: _chartStyle,
              planets: raw.planets,
              size: MediaQuery.of(context).size.width.clamp(280, 380) - 32,
            ),
          ),
          const SizedBox(height: 14),
          Text(
            '* Retrograde   •   ^ Combust   •   Lahiri Ayanamsa: ${raw.ayanamsaValue.toStringAsFixed(4)}°',
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      ),
    );
  }

  Widget _buildPlanetsTab(RawKundliData raw) {
    final allBodies = [raw.ascendant, ...raw.planets.values];
    return ListView.separated(
      padding: const EdgeInsets.all(16),
      itemCount: allBodies.length,
      separatorBuilder: (_, __) => const SizedBox(height: 10),
      itemBuilder: (context, idx) {
        final p = allBodies[idx];
        return CosmicGlassCard(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
          child: Row(
            children: [
              Expanded(
                flex: 3,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${p.name} (${p.sanskritName})',
                      style: const TextStyle(
                        fontWeight: FontWeight.w700,
                        color: AstroColors.goldSoft,
                      ),
                    ),
                    Text(
                      '${p.signName} ${p.formattedDegree}',
                      style: const TextStyle(fontSize: 13),
                    ),
                  ],
                ),
              ),
              Expanded(
                flex: 3,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${p.nakshatra.name} (P${p.nakshatra.pada})',
                      style: const TextStyle(fontSize: 12.5),
                    ),
                    Text(
                      'H${p.wholeSignHouse} D1 • H${p.navamsaHouse} D9 • ${p.dignity}',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ),
              ),
              if (p.isRetrograde)
                const Chip(
                  label: Text('R', style: TextStyle(fontSize: 11)),
                  visualDensity: VisualDensity.compact,
                ),
            ],
          ),
        );
      },
    );
  }

  Widget _buildDashaTab(DashaTimeline timeline) {
    final active = timeline.currentActive;
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        CosmicGlassCard(
          borderColor: AstroColors.gold,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Active Vimshottari Dasha',
                style: TextStyle(
                  color: AstroColors.goldSoft,
                  fontWeight: FontWeight.w700,
                  fontSize: 15,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                '${active.mahadasha} MD → ${active.antardasha} AD → ${active.pratyantardasha} PD',
                style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
              ),
              const SizedBox(height: 4),
              Text(
                'Birth Nakshatra: ${timeline.birthNakshatra} (${timeline.birthNakshatraLord}) • Balance: ${timeline.balanceYearsAtBirth.toStringAsFixed(2)} yrs',
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
          ),
        ),
        const SizedBox(height: 14),
        ...timeline.mahadashas.map(
          (maha) => Card(
            color: AstroColors.cardSurface.withValues(alpha: 0.85),
            margin: const EdgeInsets.only(bottom: 8),
            child: ExpansionTile(
              title: Text(
                '${maha.planet} Mahadasha (${maha.years.toStringAsFixed(1)}y)',
                style: TextStyle(
                  color: maha.planet == active.mahadasha
                      ? AstroColors.gold
                      : AstroColors.starlight,
                  fontWeight: FontWeight.w600,
                ),
              ),
              subtitle: Text('${maha.startDate} → ${maha.endDate}'),
              children: maha.antardashas
                  .map(
                    (ad) => ListTile(
                      dense: true,
                      title: Text('${maha.planet} - ${ad.planet}'),
                      trailing: Text(
                        '${ad.startDate} to ${ad.endDate}',
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ),
                  )
                  .toList(),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildPredictionsTab(
    KundliAIInterpretation ai,
    List<YogaDetectionResult> yogas,
  ) {
    final sections = <(String, String)>[
      ('Executive Summary', ai.executiveSummary),
      ('Core Personality & Lagna', ai.corePersonalityAndLagna),
      ('Career & Financial Growth', ai.careerAndFinancialGrowth),
      ('Marriage & Relationships', ai.marriageAndRelationships),
      ('Health Tendencies', ai.healthTendencies),
      ('Active Dasha Forecast', ai.activeDashaForecast),
    ];

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        ...sections.map(
          (s) => Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: CosmicGlassCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    s.$1,
                    style: const TextStyle(
                      color: AstroColors.goldSoft,
                      fontWeight: FontWeight.w700,
                      fontSize: 15,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(s.$2),
                ],
              ),
            ),
          ),
        ),
        CosmicGlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Detected Yogas & Doshas',
                style: TextStyle(
                  color: AstroColors.goldSoft,
                  fontWeight: FontWeight.w700,
                  fontSize: 15,
                ),
              ),
              const SizedBox(height: 8),
              ...yogas.where((y) => y.isPresent).map(
                    (y) => ListTile(
                      contentPadding: EdgeInsets.zero,
                      title: Text('${y.name} (${y.sanskritName})'),
                      subtitle: Text(y.details),
                      trailing: Chip(label: Text(y.severity.toUpperCase())),
                    ),
                  ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        CosmicGlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Traditional Vedic Remedies',
                style: TextStyle(
                  color: AstroColors.goldSoft,
                  fontWeight: FontWeight.w700,
                  fontSize: 15,
                ),
              ),
              const SizedBox(height: 8),
              ...ai.traditionalVedicRemedies.map(
                (r) => Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '• ${r.title} (${r.category})',
                        style: const TextStyle(fontWeight: FontWeight.w600),
                      ),
                      const SizedBox(height: 2),
                      Text(r.instruction),
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
