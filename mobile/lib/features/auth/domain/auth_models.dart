class UserModel {
  const UserModel({
    required this.id,
    this.email,
    this.phone,
    required this.fullName,
    this.gender,
    required this.preferredLanguage,
    required this.walletCredits,
    required this.isActive,
  });

  final String id;
  final String? email;
  final String? phone;
  final String fullName;
  final String? gender;
  final String preferredLanguage;
  final int walletCredits;
  final bool isActive;

  factory UserModel.fromJson(Map<String, dynamic> json) => UserModel(
        id: json['id'] as String,
        email: json['email'] as String?,
        phone: json['phone'] as String?,
        fullName: json['full_name'] as String,
        gender: json['gender'] as String?,
        preferredLanguage: (json['preferred_language'] as String?) ?? 'en',
        walletCredits: (json['wallet_credits'] as num).toInt(),
        isActive: (json['is_active'] as bool?) ?? true,
      );

  UserModel copyWith({
    String? fullName,
    String? preferredLanguage,
    int? walletCredits,
  }) =>
      UserModel(
        id: id,
        email: email,
        phone: phone,
        fullName: fullName ?? this.fullName,
        gender: gender,
        preferredLanguage: preferredLanguage ?? this.preferredLanguage,
        walletCredits: walletCredits ?? this.walletCredits,
        isActive: isActive,
      );
}

class BirthProfileModel {
  const BirthProfileModel({
    required this.id,
    required this.userId,
    required this.profileName,
    required this.dob,
    required this.tob,
    required this.placeName,
    required this.latitude,
    required this.longitude,
    required this.timezoneOffset,
    this.timezoneName,
    required this.isPrimary,
  });

  final String id;
  final String userId;
  final String profileName;
  final String dob;
  final String tob;
  final String placeName;
  final double latitude;
  final double longitude;
  final double timezoneOffset;
  final String? timezoneName;
  final bool isPrimary;

  factory BirthProfileModel.fromJson(Map<String, dynamic> json) =>
      BirthProfileModel(
        id: json['id'] as String,
        userId: json['user_id'] as String,
        profileName: json['profile_name'] as String,
        dob: json['dob'] as String,
        tob: json['tob'] as String,
        placeName: json['place_name'] as String,
        latitude: (json['latitude'] as num).toDouble(),
        longitude: (json['longitude'] as num).toDouble(),
        timezoneOffset: (json['timezone_offset'] as num).toDouble(),
        timezoneName: json['timezone_name'] as String?,
        isPrimary: (json['is_primary'] as bool?) ?? false,
      );
}
