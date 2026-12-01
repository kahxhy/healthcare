import 'package:flutter/material.dart';
import '../services/api_service.dart';
import 'auth_screens.dart';
import 'home_shell.dart';

class SplashScreen extends StatefulWidget {
  final ApiService apiService;
  const SplashScreen({super.key, required this.apiService});

  @override
  State<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends State<SplashScreen> {
  @override
  void initState() {
    super.initState();
    _checkSession();
  }

  Future<void> _checkSession() async {
    await Future.delayed(const Duration(milliseconds: 900));
    final token = await widget.apiService.getToken();
    if (!mounted) return;
    Navigator.of(context).pushReplacement(
      MaterialPageRoute(
        builder: (_) => (token != null && token.isNotEmpty)
            ? HomeShell(apiService: widget.apiService)
            : OnboardingScreen(apiService: widget.apiService),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return const Scaffold(
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(Icons.health_and_safety_rounded, size: 72, color: Color(0xFF22D3EE)),
            SizedBox(height: 16),
            Text('HealthCare AI', style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold)),
            SizedBox(height: 8),
            Text('Your Health. Your Data. Smarter Healthcare.', style: TextStyle(color: Colors.white70)),
          ],
        ),
      ),
    );
  }
}

class OnboardingScreen extends StatelessWidget {
  final ApiService apiService;
  const OnboardingScreen({super.key, required this.apiService});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Spacer(),
              const Icon(Icons.biotech_rounded, size: 64, color: Color(0xFF22D3EE)),
              const SizedBox(height: 20),
              const Text(
                'Understand Your Symptoms & Lab Reports',
                style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 12),
              const Text(
                'Educational AI healthcare assistance with safety-first emergency triage (112), lab value explanations, and secure personal history.',
                style: TextStyle(color: Colors.white70, height: 1.5),
              ),
              const SizedBox(height: 20),
              Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: Colors.amber.withOpacity(0.12),
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: Colors.amber.withOpacity(0.4)),
                ),
                child: const Text(
                  'Disclaimer: HealthCare AI does not provide a confirmed diagnosis or prescribe medications. In an emergency, call 112 immediately.',
                  style: TextStyle(fontSize: 12, color: Colors.amberAccent),
                ),
              ),
              const Spacer(),
              SizedBox(
                width: double.infinity,
                child: FilledButton(
                  onPressed: () => Navigator.push(
                    context,
                    MaterialPageRoute(builder: (_) => LoginScreen(apiService: apiService)),
                  ),
                  child: const Text('Get Started'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
