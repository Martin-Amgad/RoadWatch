import 'dart:io';

import 'package:image_picker/image_picker.dart';

import 'image_source_service.dart';

class ImagePickerService implements ImageSourceService {
  ImagePickerService([ImagePicker? picker]) : _picker = picker ?? ImagePicker();

  static const double _maxDimension = 1280;
  static const int _imageQuality = 85;

  final ImagePicker _picker;

  @override
  Future<File?> pick(PhotoSource source) async {
    final picked = await _picker.pickImage(
      source: source == PhotoSource.camera
          ? ImageSource.camera
          : ImageSource.gallery,
      maxWidth: _maxDimension,
      maxHeight: _maxDimension,
      imageQuality: _imageQuality,
    );
    return picked == null ? null : File(picked.path);
  }
}