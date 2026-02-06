import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Activity, File, FolderOpen } from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import api from '../lib/api';

interface StatsProps {
    incidentId: number;
}

export function IncidentStats({ incidentId }: StatsProps) {
    const { data: incident } = useQuery({
        queryKey: ['incident', incidentId],
        queryFn: async () => {
            const res = await api.get(`/incidents/${incidentId}`);
            return res.data;
        }
    });

    const eventCount = incident?.events?.length || 0;
    const evidenceCount = incident?.evidence?.length || 0;
    const actionCount = incident?.actions?.length || 0;

    return (
        <div className="grid grid-cols-3 gap-4 mb-6">
            <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Recorded Events</CardTitle>
                    <Activity className="h-4 w-4 text-slate-500" />
                </CardHeader>
                <CardContent>
                    <div className="text-2xl font-bold">{eventCount}</div>
                </CardContent>
            </Card>
            <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Evidence Files</CardTitle>
                    <File className="h-4 w-4 text-slate-500" />
                </CardHeader>
                <CardContent>
                    <div className="text-2xl font-bold">{evidenceCount}</div>
                </CardContent>
            </Card>
            <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Actions</CardTitle>
                    <FolderOpen className="h-4 w-4 text-slate-500" />
                </CardHeader>
                <CardContent>
                    <div className="text-2xl font-bold">{actionCount}</div>
                </CardContent>
            </Card>
        </div>
    )
}
