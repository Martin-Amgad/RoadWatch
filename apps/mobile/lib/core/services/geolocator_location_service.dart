import 'package:geolocator/geolocator.dart';

import '../../features/report/domain/report_models.dart';
import 'location_service.dart';

class GeolocatorLocationService implements LocationService {
  static const Duration _locationTimeout = Duration(seconds: 15);

  @override
  Future<LocationResult> getCurrentLocation() async {
    try {
      if (!await Geolocator.isLocationServiceEnabled()) {
        return const LocationResult(LocationStatus.servicesDisabled);
      }

      final permission = await _resolvePermission();
      if (permission == LocationPermission.deniedForever) {
        return const LocationResult(LocationStatus.permanentlyDenied);
      }
      if (permission == LocationPermission.denied ||
          permission == LocationPermission.unableToDetermine) {
        return const LocationResult(LocationStatus.denied);
      }

      final position = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(
          accuracy: LocationAccuracy.high,
          timeLimit: _locationTimeout,
        ),
      );
      return LocationResult(
        LocationStatus.found,
        Coordinates(
          latitude: position.latitude,
          longitude: position.longitude,
        ),
      );
    } on Exception {
      return const LocationResult(LocationStatus.unavailable);
    }
  }

  Future<LocationPermission> _resolvePermission() async {
    final current = await Geolocator.checkPermission();
    if (current == LocationPermission.denied) {
      return Geolocator.requestPermission();
    }
    return current;
  }

  @override
  Future<void> openSettings(LocationStatus status) async {
    if (status == LocationStatus.servicesDisabled) {
      await Geolocator.openLocationSettings();
    } else {
      await Geolocator.openAppSettings();
    }
  }
}