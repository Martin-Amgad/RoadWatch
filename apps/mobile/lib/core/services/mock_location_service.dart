import '../../features/report/domain/report_models.dart';
import 'location_service.dart';

class MockLocationService implements LocationService {
  const MockLocationService({this.status = LocationStatus.found});

  static const Coordinates _sampleCoordinates =
      Coordinates(latitude: 30.0444, longitude: 31.2357);

  final LocationStatus status;

  @override
  Future<LocationResult> getCurrentLocation() async {
    await Future<void>.delayed(const Duration(milliseconds: 400));
    return status == LocationStatus.found
        ? const LocationResult(LocationStatus.found, _sampleCoordinates)
        : LocationResult(status);
  }

  @override
  Future<void> openSettings(LocationStatus status) async {}
}