import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '../lib/api';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Card, CardHeader, CardTitle, CardContent } from './ui/card';
import { Link, Check, X } from 'lucide-react';

interface CitationManagerProps {
    eventId: number;
    incidentId: number;
    onClose?: () => void;
}

export function CitationManager({ eventId, incidentId, onClose }: CitationManagerProps) {
    const queryClient = useQueryClient();
    const [selectedEvidenceId, setSelectedEvidenceId] = useState<number | null>(null);
    const [timestampStart, setTimestampStart] = useState('');
    const [notes, setNotes] = useState('');

    // Fetch Evidence for this Incident
    const { data: evidenceList } = useQuery({
        queryKey: ['incident', incidentId, 'evidence'],
        queryFn: async () => {
            const res = await api.get(`/incidents/${incidentId}`); // Full incident has evidence list
            return res.data.evidence || [];
        }
    });

    // Create Citation Mutation
    const createCitationMutation = useMutation({
        mutationFn: async () => {
            if (!selectedEvidenceId) return;

            await api.post('/citations', {
                evidence_id: selectedEvidenceId,
                event_id: eventId,
                citation_type: 'supports',
                timestamp_start: timestampStart,
                notes: notes
            });
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['incident', incidentId] }); // Refresh timeline to show citation
            if (onClose) onClose();
        }
    });

    return (
        <Card className="w-full mt-2 border-l-4 border-l-blue-500 bg-slate-50">
            <CardHeader className="py-2 px-4">
                <CardTitle className="text-sm font-medium flex justify-between items-center">
                    <span>Attach Evidence</span>
                    <Button variant="ghost" size="sm" onClick={onClose}><X className="w-3 h-3" /></Button>
                </CardTitle>
            </CardHeader>
            <CardContent className="px-4 pb-4 space-y-3">

                {/* 1. Select Evidence */}
                <div>
                    <label className="text-xs font-semibold text-slate-500 mb-1 block">Select Source File</label>
                    <div className="grid grid-cols-1 gap-2 max-h-32 overflow-y-auto">
                        {evidenceList?.map((ev: any) => (
                            <div
                                key={ev.id}
                                onClick={() => setSelectedEvidenceId(ev.id)}
                                className={`p-2 rounded text-xs cursor-pointer border ${selectedEvidenceId === ev.id ? 'bg-blue-100 border-blue-500 ring-1 ring-blue-500' : 'bg-white border-slate-200 hover:border-blue-300'}`}
                            >
                                <div className="font-medium truncate">{ev.original_filename}</div>
                                <div className="text-slate-400 font-mono text-[10px]">{ev.mime_type}</div>
                            </div>
                        ))}
                    </div>
                </div>

                {/* 2. Metadata */}
                {selectedEvidenceId && (
                    <div className="grid grid-cols-2 gap-2">
                        <div>
                            <label className="text-xs font-semibold text-slate-500 mb-1 block">Timestamp</label>
                            <Input
                                placeholder="00:00:00"
                                value={timestampStart}
                                onChange={(e) => setTimestampStart(e.target.value)}
                                className="h-8 text-xs bg-white"
                            />
                        </div>
                        <div>
                            <label className="text-xs font-semibold text-slate-500 mb-1 block">Note</label>
                            <Input
                                placeholder="Proves location..."
                                value={notes}
                                onChange={(e) => setNotes(e.target.value)}
                                className="h-8 text-xs bg-white"
                            />
                        </div>
                    </div>
                )}

                <Button
                    size="sm"
                    className="w-full text-xs"
                    disabled={!selectedEvidenceId || createCitationMutation.isPending}
                    onClick={() => createCitationMutation.mutate()}
                >
                    {createCitationMutation.isPending ? 'Linking...' : 'Link Evidence'}
                </Button>
            </CardContent>
        </Card>
    );
}
