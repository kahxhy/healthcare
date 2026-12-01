import 'dart:io';
import 'package:dio/dio.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class ApiService {
  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000', // Android Emulator -> localhost FastAPI
  );

  final Dio _dio = Dio(BaseOptions(baseUrl: baseUrl));
  final FlutterSecureStorage _storage = const FlutterSecureStorage();

  ApiService() {
    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          final token = await _storage.read(key: 'hc_token');
          if (token != null && token.isNotEmpty) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          return handler.next(options);
        },
      ),
    );
  }

  Future<void> saveToken(String token) => _storage.write(key: 'hc_token', value: token);
  Future<String?> getToken() => _storage.read(key: 'hc_token');
  Future<void> clearToken() => _storage.delete(key: 'hc_token');

  Future<Map<String, dynamic>> login(String email, String password) async {
    final res = await _dio.post('/api/auth/login', data: {'email': email, 'password': password});
    await saveToken(res.data['access_token']);
    return res.data;
  }

  Future<Map<String, dynamic>> register(Map<String, dynamic> payload) async {
    final res = await _dio.post('/api/auth/register', data: payload);
    await saveToken(res.data['access_token']);
    return res.data;
  }

  Future<Map<String, dynamic>> getDashboardSummary() async =>
      (await _dio.get('/api/dashboard/summary')).data;

  Future<List<dynamic>> getSymptomCatalog() async =>
      (await _dio.get('/api/symptoms/catalog')).data['symptoms'];

  Future<Map<String, dynamic>> analyzeSymptoms(Map<String, dynamic> payload) async =>
      (await _dio.post('/api/symptoms/analyze', data: payload)).data;

  Future<Map<String, dynamic>> uploadReport(File file, String category) async {
    final formData = FormData.fromMap({
      'report_category': category,
      'file': await MultipartFile.fromFile(file.path, filename: file.uri.pathSegments.last),
    });
    return (await _dio.post('/api/reports/upload', data: formData)).data;
  }

  Future<Map<String, dynamic>> sendChatMessage(String message) async =>
      (await _dio.post('/api/chat/message', data: {
        'message': message,
        'include_context': true,
        'consent_confirmed': true,
      })).data;

  Future<List<dynamic>> getChatHistory() async =>
      (await _dio.get('/api/chat/history')).data['messages'];

  Future<List<dynamic>> getSymptomHistory() async =>
      (await _dio.get('/api/symptoms/history')).data['history'];

  Future<List<dynamic>> getReports() async =>
      (await _dio.get('/api/reports')).data['reports'];

  Future<Map<String, dynamic>> createCombinedAssessment(int? symptomId, int? reportId) async =>
      (await _dio.post('/api/assessment/combined', data: {
        'symptom_assessment_id': symptomId,
        'medical_report_id': reportId,
      })).data;
}
