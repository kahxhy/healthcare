import 'package:flutter/material.dart';
import 'services/api_service.dart';
import 'screens/splash_screen.dart';

void main() {
  runApp(HealthCareAiApp());
}

class HealthCareAiApp extends StatelessWidget {
  final ApiService apiService = ApiService();

  HealthCareAiApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'HealthCare AI',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xFF060B1E),
        colorScheme: const ColorScheme.dark(
          primary: Color(0xFF22D3EE),
          secondary: Color(0xFF6366F1),
          surface: Color(0xFF0F172A),
          error: Color(0xFFF43F5E),
        ),
        cardTheme: CardThemeData(
          color: const Color(0xFF0F172A),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(20),
            side: BorderSide(color: const Color(0xFF22D3EE).withOpacity(0.2)),
          ),
        ),
      ),
      home: SplashScreen(apiService: apiService),
    );
  }
}
