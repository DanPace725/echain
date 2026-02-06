
import React from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { format } from 'date-fns';
import { FileText, Download, CheckCircle, Clock, AlertCircle } from 'lucide-react';
import api from '../lib/api';
import { Button } from './ui/button';
import { Card, CardHeader, CardTitle, CardContent } from './ui/card';

interface Action {
    id: number;
    title: string;
    status: string;
    due_date: string;
    generated_content?: string;
}

interface ActionDashboardProps {
    incidentId: number;
}

export function ActionDashboard({ incidentId }: ActionDashboardProps) {
    const queryClient = useQueryClient();

    // Fetch Actions
    const { data: actions, isLoading } = useQuery({
        queryKey: ['incident', incidentId, 'actions'],
        queryFn: async () => {
            const res = await api.get(`/actions/?incident_id=${incidentId}`);
            return res.data;
        }
    });

    // Generate Action Mutation
    const generateActionMutation = useMutation({
        mutationFn: async () => {
            return await api.post(`/actions/generate/${incidentId}`);
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['incident', incidentId, 'actions'] });
        }
    });

    // Download PDF Handler
    const handleDownloadPdf = async (actionId: number, title: string) => {
        try {
            const response = await api.get(`/actions/${actionId}/pdf`, {
                responseType: 'blob', // Important for binary data
            });

            // Create blob link to download
            const url = window.URL.createObjectURL(new Blob([response.data]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', `${title.replace(/[^a-z0-9]/gi, '_').toLowerCase()}.pdf`);
            document.body.appendChild(link);
            link.click();
            link.parentNode?.removeChild(link);
        } catch (error) {
            console.error("Failed to download PDF", error);
            alert("Failed to download PDF. Please try again.");
        }
    };

    if (isLoading) return <div>Loading actions...</div>;

    return (
        <div className="space-y-4">
            <div className="flex justify-between items-center">
                <h3 className="text-lg font-semibold text-slate-900">Action Queue</h3>
                <Button
                    onClick={() => generateActionMutation.mutate()}
                    disabled={generateActionMutation.isPending}
                    size="sm"
                >
                    {generateActionMutation.isPending ? 'Generating...' : 'Check for New Actions'}
                </Button>
            </div>

            <div className="grid grid-cols-1 gap-4">
                {actions?.length === 0 && (
                    <div className="text-center py-8 text-slate-500 bg-slate-50 rounded-lg border border-dashed border-slate-300">
                        <p>No actions pending. Click "Check for New Actions" to analyze the incident.</p>
                    </div>
                )}

                {actions?.map((action: Action) => (
                    <Card key={action.id} className="overflow-hidden">
                        <div className="flex flex-col sm:flex-row">
                            {/* Status Indicator Stripe */}
                            <div className={`w-full sm:w-2 h-2 sm:h-auto ${action.status === 'completed' ? 'bg-green-500' :
                                    action.status === 'generated' ? 'bg-blue-500' : 'bg-amber-400'
                                }`} />

                            <CardContent className="flex-1 p-4 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
                                <div>
                                    <div className="flex items-center gap-2 mb-1">
                                        <h4 className="font-semibold text-slate-900">{action.title}</h4>
                                        <span className={`text-[10px] uppercase font-bold px-2 py-0.5 rounded-full ${action.status === 'completed' ? 'bg-green-100 text-green-700' : 'bg-blue-100 text-blue-700'
                                            }`}>
                                            {action.status}
                                        </span>
                                    </div>
                                    <div className="flex items-center text-xs text-slate-500 gap-4">
                                        <span className="flex items-center">
                                            <Clock className="w-3 h-3 mr-1" />
                                            Due: {format(new Date(action.due_date), "MMM d, yyyy")}
                                        </span>
                                    </div>
                                </div>

                                <div className="flex gap-2 w-full sm:w-auto">
                                    {action.status === 'generated' || action.status === 'completed' ? (
                                        <Button
                                            variant="outline"
                                            size="sm"
                                            className="gap-2 flex-1 sm:flex-none"
                                            onClick={() => handleDownloadPdf(action.id, action.title)}
                                        >
                                            <Download className="w-4 h-4" />
                                            Download PDF
                                        </Button>
                                    ) : (
                                        <Button size="sm" variant="secondary" className="gap-2" disabled>
                                            <AlertCircle className="w-4 h-4" />
                                            Pending Generation
                                        </Button>
                                    )}
                                </div>
                            </CardContent>
                        </div>
                    </Card>
                ))}
            </div>
        </div>
    );
}
