import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query';
import { TimelineBuilder } from './components/TimelineBuilder';
import { EvidenceUploader } from './components/EvidenceUploader';
import { ActionList } from './components/ActionList';
import { ClaimsPanel } from './components/ClaimsPanel';
import { CasePulse } from './components/CasePulse';
import { IncidentList } from './components/IncidentList';
import { Button } from './components/ui/button';
import { useState } from 'react';
import { format } from 'date-fns';
import api from './lib/api';

// Lucide icons
import { File as FileIcon } from 'lucide-react';

const queryClient = new QueryClient();

function IncidentDetail({ incidentId }: { incidentId: number }) {
  const { data: incident } = useQuery({
    queryKey: ['incident', incidentId],
    queryFn: async () => {
      const res = await api.get(`/incidents/${incidentId}`);
      return res.data;
    }
  });

  return (
    <div className="space-y-8">
      <header className="space-y-2 flex justify-between items-start">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">
            {incident?.title || `Incident #${incidentId}`}
          </h1>
          <p className="text-slate-500">
            Case File • {incident?.created_at ? format(new Date(incident.created_at), "MMM d, yyyy") : 'Loading...'}
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            onClick={() => {
              window.open(`http://localhost:8000/export/case/${incidentId}`, "_blank");
            }}
          >
            Download PDF
          </Button>
          <Button
            variant="default"
            onClick={() => {
              window.open(`http://localhost:8000/export/packet/${incidentId}`, "_blank");
            }}
          >
            Export Complaint Packet
          </Button>
        </div>
      </header>

      <CasePulse incidentId={incidentId} />

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        {/* Left Column: Timeline + Claims */}
        <div className="lg:col-span-3 space-y-6">
          <section>
            <h2 className="text-lg font-semibold mb-4">Timeline</h2>
            <TimelineBuilder incidentId={incidentId} />
          </section>

          <section className="bg-white p-4 rounded-lg border border-slate-200">
            <ClaimsPanel incidentId={incidentId} />
          </section>
        </div>

        {/* Right Column: Evidence & Actions */}
        <div className="lg:col-span-2 space-y-6">
          <section>
            <h2 className="text-lg font-semibold mb-4">Evidence Vault</h2>
            <EvidenceUploader incidentId={incidentId} onUploadComplete={() => queryClient.invalidateQueries()} />

            {/* Evidence List */}
            <div className="space-y-2 mt-4">
              {incident?.evidence?.length > 0 ? (
                incident.evidence.map((ev: any) => (
                  <div key={ev.id} className="flex items-center justify-between p-3 bg-white border border-slate-200 rounded-md text-sm">
                    <div className="flex items-center overflow-hidden">
                      <FileIcon className="w-4 h-4 text-slate-400 mr-2 flex-shrink-0" />
                      <div className="flex flex-col min-w-0">
                        <span className="font-medium truncate items-center">{ev.original_filename}</span>
                        <span className="text-xs text-slate-500">
                          {ev.mime_type} • {Math.round(ev.size_bytes / 1024)} KB
                        </span>
                      </div>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-blue-600 hover:text-blue-800 hover:bg-blue-50"
                      onClick={() => {
                        // Construct URL based on file extension and hash
                        // This mirrors how we save it in vault.py
                        const ext = ev.original_filename.substring(ev.original_filename.lastIndexOf('.'));
                        const url = `http://localhost:8000/files/${ev.file_hash}${ext}`;
                        window.open(url, '_blank');
                      }}
                    >
                      View
                    </Button>
                  </div>
                ))
              ) : (
                <p className="text-xs text-center text-slate-400 py-2">No evidence uploaded yet.</p>
              )}
            </div>
          </section>

          <section>
            <ActionList incidentId={incidentId} />
          </section>
        </div>
      </div>
    </div>
  );
}

function Dashboard() {
  const [selectedIncidentId, setSelectedIncidentId] = useState<number | null>(null);

  return (
    <div className="min-h-screen bg-slate-50 font-sans text-slate-900">
      <div className="flex">
        {/* Sidebar - Incident List */}
        <aside className="w-80 min-h-screen bg-white border-r border-slate-200 p-4 sticky top-0 overflow-y-auto">
          <div className="mb-6">
            <h1 className="text-xl font-bold text-slate-900">Civic Incident OS</h1>
            <p className="text-xs text-slate-500">Evidence-to-Action Platform</p>
          </div>
          <IncidentList
            onSelectIncident={setSelectedIncidentId}
            selectedId={selectedIncidentId ?? undefined}
          />
        </aside>

        {/* Main Content */}
        <main className="flex-1 p-8">
          <div className="max-w-5xl mx-auto">
            {selectedIncidentId ? (
              <IncidentDetail incidentId={selectedIncidentId} />
            ) : (
              <div className="text-center py-20 text-slate-500">
                <h2 className="text-2xl font-semibold mb-2">Welcome to echain</h2>
                <p className="mb-4">Select a case from the sidebar or create a new one to get started.</p>
                <p className="text-sm italic">
                  Build legally-useful, auditable case files with confidence-scored claims and evidence tracking.
                </p>
              </div>
            )}
          </div>
        </main>
      </div>
    </div>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Dashboard />
    </QueryClientProvider>
  )
}

export default App
