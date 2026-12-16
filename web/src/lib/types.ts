export type LanguageCode = "en" | "hi";
export type DominantHand = "left" | "right";
export type GenderType = "male" | "female" | "non_binary" | "prefer_not_to_say";

export interface User {
  id: string;
  email: string | null;
  phone: string | null;
  full_name: string;
  gender: GenderType | null;
  preferred_language: LanguageCode;
  wallet_credits: number;
  is_active: boolean;
  created_at: string;
}

export interface BirthProfile {
  id: string;
  user_id: string;
  profile_name: string;
  dob: string;
  tob: string;
  place_name: string;
  latitude: number;
  longitude: number;
  timezone_offset: number;
  timezone_name: string | null;
  is_primary: boolean;
  created_at: string;
  updated_at: string;
}

export interface NakshatraInfo {
  index: number;
  name: string;
  lord: string;
  pada: number;
  degree_in_nakshatra: number;
}

export interface PlanetPosition {
  name: string;
  sanskrit_name: string;
  longitude: number;
  degree_in_sign: number;
  formatted_degree: string;
  speed_longitude: number;
  sign_index: number;
  sign_name: string;
  sign_lord: string;
  is_retrograde: boolean;
  is_combust: boolean;
  dignity: string;
  whole_sign_house: number;
  bhava_chalit_house: number;
  navamsa_sign_index: number;
  navamsa_sign_name: string;
  navamsa_house: number;
  nakshatra: NakshatraInfo;
}

export interface HousePlacement {
  house_number: number;
  sign_index: number;
  sign_name: string;
  sign_lord: string;
  cusp_longitude: number;
  planets_in_house: string[];
}

export interface ChartData {
  chart_type: "D1" | "D9" | "BHAVA_CHALIT";
  ascendant_sign_index: number;
  ascendant_sign_name: string;
  houses: HousePlacement[];
}

export interface AntardashaPeriod {
  planet: string;
  start_date: string;
  end_date: string;
  duration_days: number;
}

export interface MahadashaPeriod {
  planet: string;
  start_date: string;
  end_date: string;
  years: number;
  is_balance_at_birth: boolean;
  antardashas: AntardashaPeriod[];
}

export interface DashaTimeline {
  system: "Vimshottari";
  birth_nakshatra: string;
  birth_nakshatra_lord: string;
  moon_longitude: number;
  balance_years_at_birth: number;
  current_active: {
    reference_date: string;
    mahadasha: string;
    mahadasha_start: string;
    mahadasha_end: string;
    antardasha: string;
    antardasha_start: string;
    antardasha_end: string;
    pratyantardasha: string;
    pratyantardasha_start: string;
    pratyantardasha_end: string;
  };
  mahadashas: MahadashaPeriod[];
}

export interface YogaDetectionResult {
  code: string;
  name: string;
  sanskrit_name: string;
  category: "auspicious" | "dosha";
  is_present: boolean;
  severity: string;
  involved_planets: string[];
  houses_involved: number[];
  details: string;
}

export interface BPHSRuleMatch {
  rule_code: string;
  chapter_number: number;
  shloka_range: string;
  page_number: number;
  rule_category: string;
  title: string;
  match_reason: string;
  shloka_text: string;
  commentary_notes: string;
}

export interface BPHSMatchedDossier {
  lagna_and_functional_nature: BPHSRuleMatch[];
  bhava_lord_effects: BPHSRuleMatch[];
  house_by_house_effects: BPHSRuleMatch[];
  active_yogas_and_doshas: BPHSRuleMatch[];
  planetary_avasthas: BPHSRuleMatch[];
  karakamsa_and_padas: BPHSRuleMatch[];
  upagraha_effects: BPHSRuleMatch[];
  strength_and_longevity_principles: BPHSRuleMatch[];
  total_rules_matched: number;
}

export interface BPHSExtendedData {
  shodashvarga: Record<string, Record<string, number>>;
  vimsopaka_bala: Record<
    string,
    {
      planet: string;
      shadvarga: number;
      saptavarga: number;
      dasavarga: number;
      shodashvarga: number;
    }
  >;
  shadbala: Record<
    string,
    {
      planet: string;
      sthana_bala: number;
      dig_bala: number;
      kala_bala: number;
      cheshta_bala: number;
      naisargika_bala: number;
      drik_bala: number;
      total_virupas: number;
      total_rupas: number;
      required_rupas: number;
      is_strong: boolean;
      ishta_bala: number;
      kashta_bala: number;
    }
  >;
  upagrahas: Record<
    string,
    {
      name: string;
      sign_name: string;
      whole_sign_house: number;
      formatted_degree: string;
    }
  >;
  bhava_padas: Array<{
    house_number: number;
    code: string;
    sign_name: string;
    pada_house_from_lagna: number;
  }>;
  chara_karakas: Array<{
    karaka_code: string;
    karaka_name: string;
    planet: string;
    degree_in_sign: number;
    navamsa_sign_name: string;
  }>;
  karakamsa_sign_name: string;
  avasthas: Record<
    string,
    {
      planet: string;
      baladi: string;
      jagradadi: string;
      deeptadi: string;
      lajjitadi: string[];
      sayanadi: string;
    }
  >;
  lagna_functional_profile: {
    lagna_sign: string;
    yogakarakas: string[];
    functional_benefics: string[];
    functional_malefics: string[];
    maraka_planets: string[];
  };
}

export interface RawKundliData {
  ayanamsa_type: "LAHIRI";
  ayanamsa_value: number;
  julian_day_ut: number;
  birth_datetime_local: string;
  birth_datetime_utc: string;
  latitude: number;
  longitude: number;
  timezone_offset: number;
  ephemeris_mode: "SWIEPH" | "MOSEPH";
  ascendant: PlanetPosition;
  planets: Record<string, PlanetPosition>;
  d1_chart: ChartData;
  d9_chart: ChartData;
  bhava_chalit_chart: ChartData;
  vimshottari_dasha: DashaTimeline;
  yogas: YogaDetectionResult[];
  bphs_extended?: BPHSExtendedData | null;
}

export interface RemedyItem {
  category: string;
  title: string;
  instruction: string;
  recommended_day: string | null;
}

export interface KundliAIInterpretation {
  executive_summary: string;
  core_personality_and_lagna: string;
  career_and_financial_growth: string;
  marriage_and_relationships: string;
  health_tendencies: string;
  active_dasha_forecast: string;
  yoga_and_dosha_insights: string[];
  traditional_vedic_remedies: RemedyItem[];
}

export interface KundliReport {
  id: string;
  profile_id: string;
  raw_astronomical_json: RawKundliData;
  ai_interpretation_json: KundliAIInterpretation;
  language: LanguageCode;
  ai_provider: string | null;
  ai_model: string | null;
  created_at: string;
}

export interface PalmistryAIReading {
  is_valid_palm: boolean;
  rejection_reason: string | null;
  image_quality_score: number;
  hand_element_type: string;
  finger_ratios: {
    index_vs_ring_ratio: string;
    thumb_flexibility_and_will: string;
    finger_setting_summary: string;
  } | null;
  major_lines: Array<{
    line_name: string;
    visibility: string;
    shape_and_length: string;
    interpretation: string;
  }>;
  minor_lines: Array<{
    line_name: string;
    visibility: string;
    shape_and_length: string;
    interpretation: string;
  }>;
  mounts: Array<{
    mount_name: string;
    prominence: string;
    special_markings: string;
    interpretation: string;
  }>;
  overall_summary: string | null;
  guidance_remedies: RemedyItem[];
}

export interface PalmistryReport {
  id: string;
  user_id: string;
  image_storage_url: string;
  dominant_hand: DominantHand;
  image_quality_score: number;
  ai_reading_json: PalmistryAIReading;
  language: LanguageCode;
  created_at: string;
}

export interface LoShuCell {
  number: number;
  count: number;
  is_present: boolean;
  planet_ruler: string;
}

export interface LoShuPlane {
  code: string;
  name: string;
  numbers: number[];
  is_active: boolean;
  completion_ratio: number;
}

export interface RawNumerologyData {
  full_name: string;
  dob: string;
  mulank: number;
  bhagyank: number;
  kua_number: number;
  life_path_number: number;
  pythagorean_expression: number;
  pythagorean_soul_urge: number;
  pythagorean_personality: number;
  chaldean_name_number: number;
  chaldean_compound_number: number;
  personal_year: number;
  loshu_matrix: number[][];
  loshu_cells: Record<string, LoShuCell>;
  present_numbers: number[];
  repeating_numbers: Record<string, number>;
  missing_numbers: number[];
  planes: LoShuPlane[];
}

export interface NumerologyAIReading {
  core_number_synthesis: string;
  name_vibration_analysis: string;
  loshu_plane_insights: Array<{
    plane_code: string;
    plane_name: string;
    status_summary: string;
    practical_advice: string;
  }>;
  missing_number_remedies: RemedyItem[];
  personal_year_forecast: string;
  lucky_colors_and_days: string[];
}

export interface NumerologyReport {
  id: string;
  profile_id: string;
  raw_numbers_json: RawNumerologyData;
  ai_reading_json: NumerologyAIReading;
  language: LanguageCode;
  created_at: string;
}

export interface ChatMessage {
  id: string;
  session_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  provider_used: string | null;
  credits_charged: number;
}

export interface ChatSession {
  id: string;
  user_id: string;
  report_type: "kundli" | "palmistry" | "numerology" | "general";
  title: string;
  language: LanguageCode;
  messages: ChatMessage[];
}

export interface CreditPack {
  pack_id: string;
  credits: number;
  price_inr: string;
  price_usd: string;
}
