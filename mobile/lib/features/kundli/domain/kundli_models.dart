class NakshatraInfo {
  const NakshatraInfo({
    required this.index,
    required this.name,
    required this.lord,
    required this.pada,
    required this.degreeInNakshatra,
  });

  final int index;
  final String name;
  final String lord;
  final int pada;
  final double degreeInNakshatra;

  factory NakshatraInfo.fromJson(Map<String, dynamic> json) => NakshatraInfo(
        index: (json['index'] as num).toInt(),
        name: json['name'] as String,
        lord: json['lord'] as String,
        pada: (json['pada'] as num).toInt(),
        degreeInNakshatra: (json['degree_in_nakshatra'] as num).toDouble(),
      );
}

class PlanetPosition {
  const PlanetPosition({
    required this.name,
    required this.sanskritName,
    required this.longitude,
    required this.degreeInSign,
    required this.formattedDegree,
    required this.signIndex,
    required this.signName,
    required this.signLord,
    required this.isRetrograde,
    required this.isCombust,
    required this.dignity,
    required this.wholeSignHouse,
    required this.bhavaChalitHouse,
    required this.navamsaSignIndex,
    required this.navamsaSignName,
    required this.navamsaHouse,
    required this.nakshatra,
  });

  final String name;
  final String sanskritName;
  final double longitude;
  final double degreeInSign;
  final String formattedDegree;
  final int signIndex;
  final String signName;
  final String signLord;
  final bool isRetrograde;
  final bool isCombust;
  final String dignity;
  final int wholeSignHouse;
  final int bhavaChalitHouse;
  final int navamsaSignIndex;
  final String navamsaSignName;
  final int navamsaHouse;
  final NakshatraInfo nakshatra;

  factory PlanetPosition.fromJson(Map<String, dynamic> json) => PlanetPosition(
        name: json['name'] as String,
        sanskritName: json['sanskrit_name'] as String,
        longitude: (json['longitude'] as num).toDouble(),
        degreeInSign: (json['degree_in_sign'] as num).toDouble(),
        formattedDegree: json['formatted_degree'] as String,
        signIndex: (json['sign_index'] as num).toInt(),
        signName: json['sign_name'] as String,
        signLord: json['sign_lord'] as String,
        isRetrograde: json['is_retrograde'] as bool,
        isCombust: json['is_combust'] as bool,
        dignity: json['dignity'] as String,
        wholeSignHouse: (json['whole_sign_house'] as num).toInt(),
        bhavaChalitHouse: (json['bhava_chalit_house'] as num).toInt(),
        navamsaSignIndex: (json['navamsa_sign_index'] as num).toInt(),
        navamsaSignName: json['navamsa_sign_name'] as String,
        navamsaHouse: (json['navamsa_house'] as num).toInt(),
        nakshatra:
            NakshatraInfo.fromJson(json['nakshatra'] as Map<String, dynamic>),
      );
}

class HousePlacement {
  const HousePlacement({
    required this.houseNumber,
    required this.signIndex,
    required this.signName,
    required this.signLord,
    required this.cuspLongitude,
    required this.planetsInHouse,
  });

  final int houseNumber;
  final int signIndex;
  final String signName;
  final String signLord;
  final double cuspLongitude;
  final List<String> planetsInHouse;

  factory HousePlacement.fromJson(Map<String, dynamic> json) => HousePlacement(
        houseNumber: (json['house_number'] as num).toInt(),
        signIndex: (json['sign_index'] as num).toInt(),
        signName: json['sign_name'] as String,
        signLord: json['sign_lord'] as String,
        cuspLongitude: (json['cusp_longitude'] as num).toDouble(),
        planetsInHouse: (json['planets_in_house'] as List<dynamic>)
            .map((e) => e.toString())
            .toList(),
      );
}

class ChartData {
  const ChartData({
    required this.chartType,
    required this.ascendantSignIndex,
    required this.ascendantSignName,
    required this.houses,
  });

  final String chartType;
  final int ascendantSignIndex;
  final String ascendantSignName;
  final List<HousePlacement> houses;

  factory ChartData.fromJson(Map<String, dynamic> json) => ChartData(
        chartType: json['chart_type'] as String,
        ascendantSignIndex: (json['ascendant_sign_index'] as num).toInt(),
        ascendantSignName: json['ascendant_sign_name'] as String,
        houses: (json['houses'] as List<dynamic>)
            .map((e) => HousePlacement.fromJson(e as Map<String, dynamic>))
            .toList(),
      );
}

class PratyantardashaPeriod {
  const PratyantardashaPeriod({
    required this.planet,
    required this.startDate,
    required this.endDate,
    required this.durationDays,
  });

  final String planet;
  final String startDate;
  final String endDate;
  final int durationDays;

  factory PratyantardashaPeriod.fromJson(Map<String, dynamic> json) =>
      PratyantardashaPeriod(
        planet: json['planet'] as String,
        startDate: json['start_date'] as String,
        endDate: json['end_date'] as String,
        durationDays: (json['duration_days'] as num).toInt(),
      );
}

class AntardashaPeriod {
  const AntardashaPeriod({
    required this.planet,
    required this.startDate,
    required this.endDate,
    required this.durationDays,
    required this.pratyantardashas,
  });

  final String planet;
  final String startDate;
  final String endDate;
  final int durationDays;
  final List<PratyantardashaPeriod> pratyantardashas;

  factory AntardashaPeriod.fromJson(Map<String, dynamic> json) =>
      AntardashaPeriod(
        planet: json['planet'] as String,
        startDate: json['start_date'] as String,
        endDate: json['end_date'] as String,
        durationDays: (json['duration_days'] as num).toInt(),
        pratyantardashas: (json['pratyantardashas'] as List<dynamic>)
            .map((e) => PratyantardashaPeriod.fromJson(e as Map<String, dynamic>))
            .toList(),
      );
}

class MahadashaPeriod {
  const MahadashaPeriod({
    required this.planet,
    required this.startDate,
    required this.endDate,
    required this.years,
    required this.isBalanceAtBirth,
    required this.antardashas,
  });

  final String planet;
  final String startDate;
  final String endDate;
  final double years;
  final bool isBalanceAtBirth;
  final List<AntardashaPeriod> antardashas;

  factory MahadashaPeriod.fromJson(Map<String, dynamic> json) =>
      MahadashaPeriod(
        planet: json['planet'] as String,
        startDate: json['start_date'] as String,
        endDate: json['end_date'] as String,
        years: (json['years'] as num).toDouble(),
        isBalanceAtBirth: (json['is_balance_at_birth'] as bool?) ?? false,
        antardashas: (json['antardashas'] as List<dynamic>)
            .map((e) => AntardashaPeriod.fromJson(e as Map<String, dynamic>))
            .toList(),
      );
}

class ActiveDashaSnapshot {
  const ActiveDashaSnapshot({
    required this.referenceDate,
    required this.mahadasha,
    required this.mahadashaStart,
    required this.mahadashaEnd,
    required this.antardasha,
    required this.antardashaStart,
    required this.antardashaEnd,
    required this.pratyantardasha,
    required this.pratyantardashaStart,
    required this.pratyantardashaEnd,
  });

  final String referenceDate;
  final String mahadasha;
  final String mahadashaStart;
  final String mahadashaEnd;
  final String antardasha;
  final String antardashaStart;
  final String antardashaEnd;
  final String pratyantardasha;
  final String pratyantardashaStart;
  final String pratyantardashaEnd;

  factory ActiveDashaSnapshot.fromJson(Map<String, dynamic> json) =>
      ActiveDashaSnapshot(
        referenceDate: json['reference_date'] as String,
        mahadasha: json['mahadasha'] as String,
        mahadashaStart: json['mahadasha_start'] as String,
        mahadashaEnd: json['mahadasha_end'] as String,
        antardasha: json['antardasha'] as String,
        antardashaStart: json['antardasha_start'] as String,
        antardashaEnd: json['antardasha_end'] as String,
        pratyantardasha: json['pratyantardasha'] as String,
        pratyantardashaStart: json['pratyantardasha_start'] as String,
        pratyantardashaEnd: json['pratyantardasha_end'] as String,
      );
}

class DashaTimeline {
  const DashaTimeline({
    required this.birthNakshatra,
    required this.birthNakshatraLord,
    required this.balanceYearsAtBirth,
    required this.currentActive,
    required this.mahadashas,
  });

  final String birthNakshatra;
  final String birthNakshatraLord;
  final double balanceYearsAtBirth;
  final ActiveDashaSnapshot currentActive;
  final List<MahadashaPeriod> mahadashas;

  factory DashaTimeline.fromJson(Map<String, dynamic> json) => DashaTimeline(
        birthNakshatra: json['birth_nakshatra'] as String,
        birthNakshatraLord: json['birth_nakshatra_lord'] as String,
        balanceYearsAtBirth: (json['balance_years_at_birth'] as num).toDouble(),
        currentActive: ActiveDashaSnapshot.fromJson(
          json['current_active'] as Map<String, dynamic>,
        ),
        mahadashas: (json['mahadashas'] as List<dynamic>)
            .map((e) => MahadashaPeriod.fromJson(e as Map<String, dynamic>))
            .toList(),
      );
}

class YogaDetectionResult {
  const YogaDetectionResult({
    required this.code,
    required this.name,
    required this.sanskritName,
    required this.category,
    required this.isPresent,
    required this.severity,
    required this.details,
  });

  final String code;
  final String name;
  final String sanskritName;
  final String category;
  final bool isPresent;
  final String severity;
  final String details;

  factory YogaDetectionResult.fromJson(Map<String, dynamic> json) =>
      YogaDetectionResult(
        code: json['code'] as String,
        name: json['name'] as String,
        sanskritName: json['sanskrit_name'] as String,
        category: json['category'] as String,
        isPresent: json['is_present'] as bool,
        severity: json['severity'] as String,
        details: json['details'] as String,
      );
}

class RawKundliData {
  const RawKundliData({
    required this.ayanamsaValue,
    required this.ascendant,
    required this.planets,
    required this.d1Chart,
    required this.d9Chart,
    required this.bhavaChalitChart,
    required this.vimshottariDasha,
    required this.yogas,
  });

  final double ayanamsaValue;
  final PlanetPosition ascendant;
  final Map<String, PlanetPosition> planets;
  final ChartData d1Chart;
  final ChartData d9Chart;
  final ChartData bhavaChalitChart;
  final DashaTimeline vimshottariDasha;
  final List<YogaDetectionResult> yogas;

  factory RawKundliData.fromJson(Map<String, dynamic> json) {
    final planetsJson = json['planets'] as Map<String, dynamic>;
    return RawKundliData(
      ayanamsaValue: (json['ayanamsa_value'] as num).toDouble(),
      ascendant:
          PlanetPosition.fromJson(json['ascendant'] as Map<String, dynamic>),
      planets: planetsJson.map(
        (key, value) => MapEntry(
          key,
          PlanetPosition.fromJson(value as Map<String, dynamic>),
        ),
      ),
      d1Chart: ChartData.fromJson(json['d1_chart'] as Map<String, dynamic>),
      d9Chart: ChartData.fromJson(json['d9_chart'] as Map<String, dynamic>),
      bhavaChalitChart: ChartData.fromJson(
        json['bhava_chalit_chart'] as Map<String, dynamic>,
      ),
      vimshottariDasha: DashaTimeline.fromJson(
        json['vimshottari_dasha'] as Map<String, dynamic>,
      ),
      yogas: (json['yogas'] as List<dynamic>)
          .map((e) => YogaDetectionResult.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

class RemedyItem {
  const RemedyItem({
    required this.category,
    required this.title,
    required this.instruction,
    this.recommendedDay,
  });

  final String category;
  final String title;
  final String instruction;
  final String? recommendedDay;

  factory RemedyItem.fromJson(Map<String, dynamic> json) => RemedyItem(
        category: json['category'] as String,
        title: json['title'] as String,
        instruction: json['instruction'] as String,
        recommendedDay: json['recommended_day'] as String?,
      );
}

class KundliAIInterpretation {
  const KundliAIInterpretation({
    required this.executiveSummary,
    required this.corePersonalityAndLagna,
    required this.careerAndFinancialGrowth,
    required this.marriageAndRelationships,
    required this.healthTendencies,
    required this.activeDashaForecast,
    required this.yogaAndDoshaInsights,
    required this.traditionalVedicRemedies,
  });

  final String executiveSummary;
  final String corePersonalityAndLagna;
  final String careerAndFinancialGrowth;
  final String marriageAndRelationships;
  final String healthTendencies;
  final String activeDashaForecast;
  final List<String> yogaAndDoshaInsights;
  final List<RemedyItem> traditionalVedicRemedies;

  factory KundliAIInterpretation.fromJson(Map<String, dynamic> json) =>
      KundliAIInterpretation(
        executiveSummary: json['executive_summary'] as String,
        corePersonalityAndLagna: json['core_personality_and_lagna'] as String,
        careerAndFinancialGrowth: json['career_and_financial_growth'] as String,
        marriageAndRelationships: json['marriage_and_relationships'] as String,
        healthTendencies: json['health_tendencies'] as String,
        activeDashaForecast: json['active_dasha_forecast'] as String,
        yogaAndDoshaInsights: (json['yoga_and_dosha_insights'] as List<dynamic>)
            .map((e) => e.toString())
            .toList(),
        traditionalVedicRemedies:
            (json['traditional_vedic_remedies'] as List<dynamic>)
                .map((e) => RemedyItem.fromJson(e as Map<String, dynamic>))
                .toList(),
      );
}

class KundliReportModel {
  const KundliReportModel({
    required this.id,
    required this.profileId,
    required this.rawAstronomical,
    required this.aiInterpretation,
    required this.language,
  });

  final String id;
  final String profileId;
  final RawKundliData rawAstronomical;
  final KundliAIInterpretation aiInterpretation;
  final String language;

  factory KundliReportModel.fromJson(Map<String, dynamic> json) =>
      KundliReportModel(
        id: json['id'] as String,
        profileId: json['profile_id'] as String,
        rawAstronomical: RawKundliData.fromJson(
          json['raw_astronomical_json'] as Map<String, dynamic>,
        ),
        aiInterpretation: KundliAIInterpretation.fromJson(
          json['ai_interpretation_json'] as Map<String, dynamic>,
        ),
        language: json['language'] as String,
      );
}
