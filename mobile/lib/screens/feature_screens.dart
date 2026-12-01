import 'dart:io';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import '../services/api_service.dart';

class DashboardScreen extends StatefulWidget {
  final ApiService apiService;
  const DashboardScreen({super.key, required this.apiService});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  Map<String, dynamic>? _summary;

  @override
  void initState() {
    super.initState();
    widget.apiService.getDashboardSummary().then((data) {
      if (mounted) setState(() => _summary = data);
    });
  }

  @override
  Widget build(BuildContext context) {
    if (_summary == null) return const Center(child: CircularProgressIndicator());
    final stats = _summary!['stats'];
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Welcome, ${_summary!['user']['full_name']}', style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
                const SizedBox(height: 6),
                Text('Assessments: ${stats['total_assessments']} • Reports: ${stats['total_reports']} • Alerts: ${stats['emergency_alerts']}'),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),
        const Card(
          child: Padding(
            padding: EdgeInsets.all(14),
            child: Text(
              'Safety Notice: Educational healthcare tool only. Never provides a confirmed diagnosis or prescription. Call 112 in emergencies.',
              style: TextStyle(fontSize: 12, color: Colors.amberAccent),
            ),
          ),
        ),
      ],
    );
  }
}

class SymptomCheckerScreen extends StatefulWidget {
  final ApiService apiService;
  const SymptomCheckerScreen({super.key, required this.apiService});

  @override
  State<SymptomCheckerScreen> createState() => _SymptomCheckerScreenState();
}

class _SymptomCheckerScreenState extends State<SymptomCheckerScreen> {
  final _mainCtrl = TextEditingController();
  String _severity = 'Moderate';
  Map<String, dynamic>? _result;

  Future<void> _analyze() async {
    final res = await widget.apiService.analyzeSymptoms({
      'main_symptom': _mainCtrl.text.trim(),
      'additional_symptoms': [],
      'duration': '1-3 days',
      'severity': _severity,
    });
    if (mounted) setState(() => _result = res);
  }

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        TextField(controller: _mainCtrl, decoration: const InputDecoration(labelText: 'Main Symptom (e.g. Fever)')),
        const SizedBox(height: 12),
        DropdownButtonFormField<String>(
          value: _severity,
          items: const ['Mild', 'Moderate', 'Severe'].map((s) => DropdownMenuItem(value: s, child: Text(s))).toList(),
          onChanged: (v) => setState(() => _severity = v ?? 'Moderate'),
          decoration: const InputDecoration(labelText: 'Severity'),
        ),
        const SizedBox(height: 16),
        FilledButton(onPressed: _analyze, child: const Text('Run Safety Check & Analysis')),
        if (_result != null) ...[
          const SizedBox(height: 16),
          if (_result!['emergency_alert']['is_emergency'] == true)
            Card(
              color: Colors.red.shade900,
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Text(_result!['emergency_alert']['warning_message']),
              ),
            )
          else
            ...(_result!['assessment']['associations'] as List).map((a) => Card(
              child: ListTile(
                title: Text(a['pattern_name']),
                subtitle: Text(a['description']),
                trailing: Text('${a['relative_match_score']}%'),
              ),
            )),
        ],
      ],
    );
  }
}

class ReportUploadScreen extends StatefulWidget {
  final ApiService apiService;
  const ReportUploadScreen({super.key, required this.apiService});

  @override
  State<ReportUploadScreen> createState() => _ReportUploadScreenState();
}

class _ReportUploadScreenState extends State<ReportUploadScreen> {
  Map<String, dynamic>? _report;

  Future<void> _pickAndUpload() async {
    final picked = await FilePicker.platform.pickFiles(type: FileType.custom, allowedExtensions: ['pdf', 'jpg', 'jpeg', 'png']);
    if (picked == null || picked.files.single.path == null) return;
    final res = await widget.apiService.uploadReport(File(picked.files.single.path!), 'Complete Blood Count (CBC)');
    if (mounted) setState(() => _report = res['report']);
  }

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        FilledButton.icon(onPressed: _pickAndUpload, icon: const Icon(Icons.upload_file), label: const Text('Pick PDF or Image Report')),
        if (_report != null) ...[
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(_report!['original_filename'], style: const TextStyle(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 8),
                  Text(_report!['summary_text']),
                ],
              ),
            ),
          ),
        ],
      ],
    );
  }
}

class ChatbotScreen extends StatefulWidget {
  final ApiService apiService;
  const ChatbotScreen({super.key, required this.apiService});

  @override
  State<ChatbotScreen> createState() => _ChatbotScreenState();
}

class _ChatbotScreenState extends State<ChatbotScreen> {
  final _msgCtrl = TextEditingController();
  List<dynamic> _messages = [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final list = await widget.apiService.getChatHistory();
    if (mounted) setState(() => _messages = list);
  }

  Future<void> _send() async {
    if (_msgCtrl.text.trim().isEmpty) return;
    final txt = _msgCtrl.text.trim();
    _msgCtrl.clear();
    await widget.apiService.sendChatMessage(txt);
    _load();
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Expanded(
          child: ListView.builder(
            padding: const EdgeInsets.all(12),
            itemCount: _messages.length,
            itemBuilder: (_, i) {
              final m = _messages[i];
              final isUser = m['sender'] == 'user';
              return Align(
                alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
                child: Card(
                  child: Padding(padding: const EdgeInsets.all(12), child: Text(m['message'])),
                ),
              );
            },
          ),
        ),
        Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              Expanded(child: TextField(controller: _msgCtrl, decoration: const InputDecoration(hintText: 'Ask a health question...'))),
              IconButton(onPressed: _send, icon: const Icon(Icons.send)),
            ],
          ),
        ),
      ],
    );
  }
}

class HistoryScreen extends StatefulWidget {
  final ApiService apiService;
  const HistoryScreen({super.key, required this.apiService});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  List<dynamic> _symptoms = [];
  List<dynamic> _reports = [];

  @override
  void initState() {
    super.initState();
    Future.wait([widget.apiService.getSymptomHistory(), widget.apiService.getReports()]).then((res) {
      if (mounted) {
        setState(() {
          _symptoms = res[0];
          _reports = res[1];
        });
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const Text('Symptom Assessments', style: TextStyle(fontWeight: FontWeight.bold)),
        ..._symptoms.map((s) => ListTile(title: Text(s['main_symptom']), subtitle: Text('${s['severity']} • ${s['duration']}'))),
        const Divider(),
        const Text('Uploaded Reports', style: TextStyle(fontWeight: FontWeight.bold)),
        ..._reports.map((r) => ListTile(title: Text(r['original_filename']), subtitle: Text('${(r['lab_values'] as List).length} values'))),
      ],
    );
  }
}
