import '../../kundli/domain/kundli_models.dart';

class LoShuCellModel {
  const LoShuCellModel({
    required this.number,
    required this.count,
    required this.isPresent,
    required this.planetRuler,
  });

  final int number;
  final int count;
  final bool isPresent;
  final String planetRuler;

  factory LoShuCellModel.fromJson(Map<String, dynamic> json) => LoShuCellModel(
        number: (json['number'] as num).toInt(),
        count: (json['count'] as num).toInt(),
        isPresent: json['is_present'] as bool,
        planetRuler: json['planet_ruler'] as String,
      );
}

class LoShuPlaneModel {
  const LoShuPlaneModel({
    required this.code,
    required this.name,
    required this.numbers,
    required this.isActive,
    required this.completionRatio,
  });

  final String code;
  final String name;
  final List<int> numbers;
  final bool isActive;
  final double completionRatio;

  factory LoShuPlaneModel.fromJson(Map<String, dynamic> json) => LoShuPlaneModel(
        code: json['code'] as String,
        name: json['name'] as String,
        numbers: (json['numbers'] as List<dynamic>)
            .map((e) => (e as num).toInt())
            .toList(),
        isActive: json['is_active'] as bool,
        completionRatio: (json['completion_ratio'] as num).toDouble(),
      );
}

class RawNumerologyData {
  const RawNumerologyData({
    required this.fullName,
    required this.dob,
    required this.mulank,
    required this.bhagyank,
    required this.kuaNumber,
    required this.lifePathNumber,
    required this.pythagoreanExpression,
    required this.pythagoreanSoulUrge,
    required this.pythagoreanPersonality,
    required this.chaldeanNameNumber,
    required this.chaldeanCompoundNumber,
    required this.personalYear,
    required this.loshuMatrix,
    required this.loshuCells,
    required this.presentNumbers,
    required this.missingNumbers,
    required this.planes,
  });

  final String fullName;
  final String dob;
  final int mulank;
  final int bhagyank;
  final int kuaNumber;
  final int lifePathNumber;
  final int pythagoreanExpression;
  final int pythagoreanSoulUrge;
  final int pythagoreanPersonality;
  final int chaldeanNameNumber;
  final int chaldeanCompoundNumber;
  final int personalYear;
  final List<List<int>> loshuMatrix;
  final Map<String, LoShuCellModel> loshuCells;
  final List<int> presentNumbers;
  final List<int> missingNumbers;
  final List<LoShuPlaneModel> planes;

  factory RawNumerologyData.fromJson(Map<String, dynamic> json) {
    final matrix = (json['loshu_matrix'] as List<dynamic>)
        .map(
          (row) => (row as List<dynamic>)
              .map((cell) => (cell as num).toInt())
              .toList(),
        )
        .toList();
    final cellsJson = json['loshu_cells'] as Map<String, dynamic>;

    return RawNumerologyData(
      fullName: json['full_name'] as String,
      dob: json['dob'] as String,
      mulank: (json['mulank'] as num).toInt(),
      bhagyank: (json['bhagyank'] as num).toInt(),
      kuaNumber: (json['kua_number'] as num).toInt(),
      lifePathNumber: (json['life_path_number'] as num).toInt(),
      pythagoreanExpression: (json['pythagorean_expression'] as num).toInt(),
      pythagoreanSoulUrge: (json['pythagorean_soul_urge'] as num).toInt(),
      pythagoreanPersonality: (json['pythagorean_personality'] as num).toInt(),
      chaldeanNameNumber: (json['chaldean_name_number'] as num).toInt(),
      chaldeanCompoundNumber: (json['chaldean_compound_number'] as num).toInt(),
      personalYear: (json['personal_year'] as num).toInt(),
      loshuMatrix: matrix,
      loshuCells: cellsJson.map(
        (k, v) => MapEntry(k, LoShuCellModel.fromJson(v as Map<String, dynamic>)),
      ),
      presentNumbers: (json['present_numbers'] as List<dynamic>)
          .map((e) => (e as num).toInt())
          .toList(),
      missingNumbers: (json['missing_numbers'] as List<dynamic>)
          .map((e) => (e as num).toInt())
          .toList(),
      planes: (json['planes'] as List<dynamic>)
          .map((e) => LoShuPlaneModel.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

class LoShuPlaneReading {
  const LoShuPlaneReading({
    required this.planeCode,
    required this.planeName,
    required this.statusSummary,
    required this.practicalAdvice,
  });

  final String planeCode;
  final String planeName;
  final String statusSummary;
  final String practicalAdvice;

  factory LoShuPlaneReading.fromJson(Map<String, dynamic> json) =>
      LoShuPlaneReading(
        planeCode: json['plane_code'] as String,
        planeName: json['plane_name'] as String,
        statusSummary: json['status_summary'] as String,
        practicalAdvice: json['practical_advice'] as String,
      );
}

class NumerologyAIReading {
  const NumerologyAIReading({
    required this.coreNumberSynthesis,
    required this.nameVibrationAnalysis,
    required this.loshuPlaneInsights,
    required this.missingNumberRemedies,
    required this.personalYearForecast,
    required this.luckyColorsAndDays,
  });

  final String coreNumberSynthesis;
  final String nameVibrationAnalysis;
  final List<LoShuPlaneReading> loshuPlaneInsights;
  final List<RemedyItem> missingNumberRemedies;
  final String personalYearForecast;
  final List<String> luckyColorsAndDays;

  factory NumerologyAIReading.fromJson(Map<String, dynamic> json) =>
      NumerologyAIReading(
        coreNumberSynthesis: json['core_number_synthesis'] as String,
        nameVibrationAnalysis: json['name_vibration_analysis'] as String,
        loshuPlaneInsights:
            ((json['loshu_plane_insights'] as List<dynamic>?) ?? [])
                .map(
                  (e) => LoShuPlaneReading.fromJson(e as Map<String, dynamic>),
                )
                .toList(),
        missingNumberRemedies:
            ((json['missing_number_remedies'] as List<dynamic>?) ?? [])
                .map((e) => RemedyItem.fromJson(e as Map<String, dynamic>))
                .toList(),
        personalYearForecast: json['personal_year_forecast'] as String,
        luckyColorsAndDays:
            ((json['lucky_colors_and_days'] as List<dynamic>?) ?? [])
                .map((e) => e.toString())
                .toList(),
      );
}

class NumerologyReportModel {
  const NumerologyReportModel({
    required this.id,
    required this.profileId,
    required this.rawNumbers,
    required this.aiReading,
    required this.language,
  });

  final String id;
  final String profileId;
  final RawNumerologyData rawNumbers;
  final NumerologyAIReading aiReading;
  final String language;

  factory NumerologyReportModel.fromJson(Map<String, dynamic> json) =>
      NumerologyReportModel(
        id: json['id'] as String,
        profileId: json['profile_id'] as String,
        rawNumbers: RawNumerologyData.fromJson(
          json['raw_numbers_json'] as Map<String, dynamic>,
        ),
        aiReading: NumerologyAIReading.fromJson(
          json['ai_reading_json'] as Map<String, dynamic>,
        ),
        language: json['language'] as String,
      );
}
