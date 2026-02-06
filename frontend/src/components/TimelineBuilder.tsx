import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { format } from 'date-fns';
import { MapPin, Clock, Eye, Users, FileText, Newspaper, Smartphone, Camera, Mic, File, Bot, Link } from 'lucide-react';
import api from '../lib/api';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Textarea } from './ui/textarea';
import { Card, CardHeader, CardTitle, CardContent } from './ui/card';
import { CitationManager } from './CitationManager';

// Source types with icons and labels
const SOURCE_TYPES = [
    { value: 'firsthand_witness', label: 'Firsthand Witness', icon: Eye, description: 'You directly observed this' },
    { value: 'third_party_witness', label: 'Third Party Witness', icon: Users, description: 'Someone else told you' },
    { value: 'official_record', label: 'Official Record', icon: FileText, description: 'Government/court documents' },
    { value: 'news_report', label: 'News Report', icon: Newspaper, description: 'Published journalism' },
    { value: 'social_media', label: 'Social Media', icon: Smartphone, description: 'Tweets, posts, unverified' },
    { value: 'photo_video', label: 'Photo/Video', icon: Camera, description: 'Visual evidence' },
    { value: 'audio_recording', label: 'Audio Recording', icon: Mic, description: 'Audio evidence' },
    { value: 'document', label: 'Document', icon: File, description: 'Contracts, receipts, letters' },
    { value: 'ai_analysis', label: 'AI Analysis', icon: Bot, description: 'AI-generated observation' },
];

const getSourceIcon = (sourceType: string) => {
    const source = SOURCE_TYPES.find(s => s.value === sourceType);
    if (source) {
        const IconComponent = source.icon;
        return <IconComponent className="w-3 h-3 mr-1" />;
    }
    return <Link className="w-3 h-3 mr-1" />;
};

const getSourceLabel = (sourceType: string) => {
    const source = SOURCE_TYPES.find(s => s.value === sourceType);
    return source?.label || sourceType;
};

interface Event {
    id: number;
    timestamp: string;
    description: string; // Fixed: was missing description in my previous read? No it was there.
    location?: string;
    source_type: string;
    source_id?: number;
    citations?: any[]; // added citations
}

interface TimelineBuilderProps {
    incidentId: number;
}

export function TimelineBuilder({ incidentId }: TimelineBuilderProps) {
    const queryClient = useQueryClient();
    const { register, handleSubmit, reset } = useForm();
    const [activeEventId, setActiveEventId] = useState<number | null>(null);

    // Fetch Incident to get events
    const { data: incident, isLoading } = useQuery({
        queryKey: ['incident', incidentId],
        queryFn: async () => {
            const res = await api.get(`/incidents/${incidentId}`);
            return res.data;
        }
    });

    const createEventMutation = useMutation({
        mutationFn: async (data: any) => {
            return await api.post(`/incidents/${incidentId}/events`, {
                ...data,
                timestamp: data.timestamp ? new Date(data.timestamp).toISOString() : new Date().toISOString()
            });
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['incident', incidentId] });
            reset();
        }
    });

    const onSubmit = (data: any) => {
        createEventMutation.mutate(data);
    };

    if (isLoading) return <div>Loading timeline...</div>;

    return (
        <div className="space-y-6">
            {/* Event List */}
            <div className="relative border-l border-slate-200 ml-4 space-y-8 pb-8">
                {incident?.events?.map((event: Event) => (
                    <div key={event.id} className="relative pl-8">
                        {/* Dot */}
                        <div className="absolute -left-[5px] top-1 h-2.5 w-2.5 rounded-full bg-slate-400 ring-4 ring-white" />

                        <div className="flex flex-col space-y-1">
                            <div className="flex items-center text-xs text-slate-500 space-x-2 flex-wrap gap-y-1">
                                <span className="flex items-center">
                                    <Clock className="w-3 h-3 mr-1" />
                                    {format(new Date(event.timestamp), "MMM d, h:mm a")}
                                </span>
                                {event.location && (
                                    <span className="flex items-center">
                                        <MapPin className="w-3 h-3 mr-1" />
                                        {event.location}
                                    </span>
                                )}
                                <span className="flex items-center px-1.5 py-0.5 bg-slate-100 rounded-full">
                                    {getSourceIcon(event.source_type)}
                                    {getSourceLabel(event.source_type)}
                                </span>
                            </div>
                            <p className="text-sm text-slate-900">{event.description}</p>

                            {/* Citations & Evidence Linking */}
                            <div className="flex flex-wrap gap-2 mt-2">
                                {event.citations?.map((cit: any) => (
                                    <div key={cit.id} className="flex items-center bg-blue-50 text-blue-700 border border-blue-200 text-xs px-2 py-1 rounded">
                                        <FileText className="w-3 h-3 mr-1" />
                                        <span>Evidence #{cit.evidence_id}</span>
                                        {cit.timestamp_start && <span className="ml-1 opacity-75">(@ {cit.timestamp_start})</span>}
                                    </div>
                                ))}
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    className="h-6 text-xs text-slate-400 hover:text-blue-600 px-2"
                                    onClick={() => setActiveEventId(activeEventId === event.id ? null : event.id)}
                                >
                                    + Link Evidence
                                </Button>
                            </div>

                            {/* Citation Manager (Conditional) */}
                            {activeEventId === event.id && (
                                <div className="mt-2">
                                    <CitationManager
                                        eventId={event.id}
                                        incidentId={incidentId}
                                        onClose={() => setActiveEventId(null)}
                                    />
                                </div>
                            )}
                        </div>
                    </div>
                ))}
            </div>

            {/* Add Event Form */}
            <Card>
                <CardHeader className="pb-3">
                    <CardTitle className="text-base">Add Timeline Event</CardTitle>
                </CardHeader>
                <CardContent>
                    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
                        <Textarea
                            placeholder="What happened? (e.g., 'Officer approached window')"
                            {...register('description', { required: true })}
                        />

                        <div className="grid grid-cols-1 gap-4">
                            <div className="grid grid-cols-2 gap-4">
                                <div>
                                    <label className="text-xs text-slate-500 mb-1 block">When did this happen?</label>
                                    <Input
                                        type="datetime-local"
                                        {...register('timestamp')}
                                    />
                                </div>
                                <div>
                                    <label className="text-xs text-slate-500 mb-1 block">Location (Optional)</label>
                                    <Input
                                        placeholder="e.g., Main St & 5th Ave"
                                        {...register('location')}
                                    />
                                </div>
                            </div>
                            <select
                                {...register('source_type')}
                                className="flex h-10 w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-950"
                            >
                                {SOURCE_TYPES.map((source) => (
                                    <option key={source.value} value={source.value}>
                                        {source.label}
                                    </option>
                                ))}
                            </select>
                        </div>

                        <Button type="submit" disabled={createEventMutation.isPending}>
                            {createEventMutation.isPending ? 'Adding...' : 'Add Event'}
                        </Button>
                    </form>
                </CardContent>
            </Card>
        </div>
    );
}
