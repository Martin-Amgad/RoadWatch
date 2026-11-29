import 'dart:io';

enum PhotoSource { camera, gallery }

abstract interface class ImageSourceService {
  Future<File?> pick(PhotoSource source);
}