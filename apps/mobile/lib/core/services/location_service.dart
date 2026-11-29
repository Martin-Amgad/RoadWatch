import '../../features/report/domain/report_models.dart';

enum LocationStatus {
  checking,
  found,
  servicesDisabled,
  denied,
  permanentlyDenied,
  unavailable,
}

class LocationResult {
  const LocationResult(this.status, [this.coordinates]);

  const LocationResult.checking() : this(LocationStatus.checking);

  final LocationStatus status;
  final Coordinates? coordinates;

  bool get isFound => status == LocationStatus.found && coordinates != null;

  bool get isChecking => status == LocationStatus.checking;
}

abstract interface class LocationService {
  Future<LocationResult> getCurrentLocation();

  Future<void> openSettings(LocationStatus status);
}