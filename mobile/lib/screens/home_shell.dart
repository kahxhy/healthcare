import 'package:flutter/material.dart';
import '../services/api_service.dart';
import 'feature_screens.dart';
import 'auth_screens.dart';

class HomeShell extends StatefulWidget {
  final ApiService apiService;
  const HomeShell({super.key, required this.apiService});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    final pages = [
      DashboardScreen(apiService: widget.apiService),
      SymptomCheckerScreen(apiService: widget.apiService),
      ReportUploadScreen(apiService: widget.apiService),
      ChatbotScreen(apiService: widget.apiService),
      HistoryScreen(apiService: widget.apiService),
    ];

    return Scaffold(
      appBar: AppBar(
        title: const Text('HealthCare AI'),
        actions: [
          IconButton(
            icon: const Icon(Icons.logout),
            onPressed: () async {
              await widget.apiService.clearToken();
              if (!context.mounted) return;
              Navigator.of(context).pushAndRemoveUntil(
                MaterialPageRoute(builder: (_) => LoginScreen(apiService: widget.apiService)),
                (_) => false,
              );
            },
          ),
        ],
      ),
      body: pages[_index],
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.dashboard_outlined), label: 'Dashboard'),
          NavigationDestination(icon: Icon(Icons.medical_services_outlined), label: 'Symptoms'),
          NavigationDestination(icon: Icon(Icons.upload_file_outlined), label: 'Reports'),
          NavigationDestination(icon: Icon(Icons.chat_bubble_outline), label: 'AI Chat'),
          NavigationDestination(icon: Icon(Icons.history), label: 'History'),
        ],
      ),
    );
  }
}
