import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { Plus, FileText, Clock, ChevronRight } from 'lucide-react';
import api from '../lib/api';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Textarea } from './ui/textarea';
import { Card, CardContent } from './ui/card';
import { cn } from '../lib/utils';
import { format } from 'date-fns';

interface Incident {
    id: number;
    title: string;
    description?: string;
    status: string;
    created_at: string;
    events: any[];
    evidence: any[];
    claims: any[];
    actions: any[];
}

interface IncidentListProps {
    onSelectIncident: (id: number) => void;
    selectedId?: number;
}

const getStatusColor = (status: string) => {
    switch (status) {
        case 'active': return 'bg-blue-100 text-blue-700';
        case 'resolved': return 'bg-green-100 text-green-700';
        case 'archived': return 'bg-slate-100 text-slate-600';
        default: return 'bg-slate-100 text-slate-600';
    }
};

export function IncidentList({ onSelectIncident, selectedId }: IncidentListProps) {
    const queryClient = useQueryClient();
    const { register, handleSubmit, reset } = useForm();
    const [isFormOpen, setIsFormOpen] = useState(false);

    const { data: incidents, isLoading } = useQuery({
        queryKey: ['incidents'],
        queryFn: async () => {
            const res = await api.get('/incidents/');
            return res.data;
        }
    });

    const createIncidentMutation = useMutation({
        mutationFn: async (data: any) => {
            return await api.post('/incidents/', data);
        },
        onSuccess: (response) => {
            queryClient.invalidateQueries({ queryKey: ['incidents'] });
            reset();
            setIsFormOpen(false);
            onSelectIncident(response.data.id);
        }
    });

    const onSubmit = (data: any) => {
        createIncidentMutation.mutate(data);
    };

    return (
        <div className="space-y-4">
            <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold">My Cases</h2>
                <Button
                    variant="default"
                    size="sm"
                    onClick={() => setIsFormOpen(!isFormOpen)}
                    className="text-sm"
                >
                    <Plus className="w-4 h-4 mr-1" />
                    New Case
                </Button>
            </div>

            {/* New Incident Form */}
            {isFormOpen && (
                <Card className="border-blue-200 bg-blue-50/50">
                    <CardContent className="pt-4">
                        <form onSubmit={handleSubmit(onSubmit)} className="space-y-3">
                            <div>
                                <label className="text-xs text-slate-500 mb-1 block">Case Title</label>
                                <Input
                                    placeholder="e.g., Traffic Stop - Downtown Feb 2026"
                                    {...register('title', { required: true })}
                                    className="bg-white"
                                />
                            </div>
                            <div>
                                <label className="text-xs text-slate-500 mb-1 block">Brief Description</label>
                                <Textarea
                                    placeholder="What happened? A brief summary..."
                                    {...register('description')}
                                    className="bg-white"
                                    rows={2}
                                />
                            </div>
                            <div className="flex gap-2">
                                <Button type="submit" size="sm" disabled={createIncidentMutation.isPending}>
                                    {createIncidentMutation.isPending ? 'Creating...' : 'Create Case'}
                                </Button>
                                <Button type="button" variant="ghost" size="sm" onClick={() => setIsFormOpen(false)}>
                                    Cancel
                                </Button>
                            </div>
                        </form>
                    </CardContent>
                </Card>
            )}

            {/* Incidents List */}
            <div className="space-y-2">
                {isLoading ? (
                    <p className="text-sm text-slate-500">Loading cases...</p>
                ) : incidents?.length === 0 ? (
                    <div className="text-center py-8 text-slate-500">
                        <FileText className="w-10 h-10 mx-auto mb-2 opacity-50" />
                        <p className="text-sm">No cases yet.</p>
                        <p className="text-xs mt-1">Create your first case to get started.</p>
                    </div>
                ) : (
                    incidents?.map((incident: Incident) => (
                        <button
                            key={incident.id}
                            onClick={() => onSelectIncident(incident.id)}
                            className={cn(
                                "w-full text-left p-4 rounded-lg border transition-all",
                                selectedId === incident.id
                                    ? "border-blue-500 bg-blue-50 ring-1 ring-blue-500"
                                    : "border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50"
                            )}
                        >
                            <div className="flex items-start justify-between gap-2">
                                <div className="flex-1 min-w-0">
                                    <h3 className="font-medium text-sm text-slate-900 truncate">
                                        {incident.title}
                                    </h3>
                                    {incident.description && (
                                        <p className="text-xs text-slate-500 mt-1 line-clamp-2">
                                            {incident.description}
                                        </p>
                                    )}
                                    <div className="flex items-center gap-3 mt-2 text-xs text-slate-400">
                                        <span className="flex items-center">
                                            <Clock className="w-3 h-3 mr-1" />
                                            {format(new Date(incident.created_at), "MMM d, yyyy")}
                                        </span>
                                        <span>{incident.events?.length || 0} events</span>
                                        <span>{incident.evidence?.length || 0} files</span>
                                    </div>
                                </div>
                                <div className="flex flex-col items-end gap-2">
                                    <span className={cn(
                                        "text-xs px-2 py-0.5 rounded-full capitalize",
                                        getStatusColor(incident.status)
                                    )}>
                                        {incident.status}
                                    </span>
                                    <ChevronRight className={cn(
                                        "w-4 h-4 transition-colors",
                                        selectedId === incident.id ? "text-blue-500" : "text-slate-300"
                                    )} />
                                </div>
                            </div>
                        </button>
                    ))
                )}
            </div>
        </div>
    );
}
