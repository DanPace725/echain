import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { CheckCircle, AlertCircle, HelpCircle, Plus } from 'lucide-react';
import api from '../lib/api';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Textarea } from './ui/textarea';
import { Card, CardContent } from './ui/card';

interface Claim {
    id: number;
    statement: string;
    confidence_score: number;
    verification_status: string;
}

interface ClaimsPanelProps {
    incidentId: number;
}

const getStatusIcon = (status: string) => {
    switch (status) {
        case 'supported':
            return <CheckCircle className="w-4 h-4 text-green-600" />;
        case 'contradicted':
            return <AlertCircle className="w-4 h-4 text-red-600" />;
        default:
            return <HelpCircle className="w-4 h-4 text-amber-500" />;
    }
};

const getConfidenceColor = (score: number) => {
    if (score >= 7) return 'bg-green-500';
    if (score >= 4) return 'bg-amber-500';
    return 'bg-red-500';
};

const getStatusLabel = (status: string) => {
    switch (status) {
        case 'supported': return 'Supported';
        case 'contradicted': return 'Contradicted';
        default: return 'Unverified';
    }
};

export function ClaimsPanel({ incidentId }: ClaimsPanelProps) {
    const queryClient = useQueryClient();
    const { register, handleSubmit, reset } = useForm();
    const [isFormOpen, setIsFormOpen] = useState(false);

    // Fetch incident to get claims
    const { data: incident, isLoading } = useQuery({
        queryKey: ['incident', incidentId],
        queryFn: async () => {
            const res = await api.get(`/incidents/${incidentId}`);
            return res.data;
        }
    });

    const createClaimMutation = useMutation({
        mutationFn: async (data: any) => {
            return await api.post(`/incidents/${incidentId}/claims`, {
                ...data,
                confidence_score: parseInt(data.confidence_score) || 0,
                verification_status: data.verification_status || 'unverified'
            });
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['incident', incidentId] });
            reset();
            setIsFormOpen(false);
        }
    });

    const updateClaimMutation = useMutation({
        mutationFn: async ({ id, data }: { id: number, data: any }) => {
            return await api.patch(`/incidents/claims/${id}`, data);
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['incident', incidentId] });
        }
    });

    const onSubmit = (data: any) => {
        createClaimMutation.mutate(data);
    };

    const handleStatusChange = (claim: Claim, newStatus: string) => {
        updateClaimMutation.mutate({
            id: claim.id,
            data: { verification_status: newStatus }
        });
    };

    if (isLoading) return <div>Loading claims...</div>;

    const claims = incident?.claims || [];

    return (
        <div className="space-y-4">
            <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold">Claims Ledger</h2>
                <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setIsFormOpen(!isFormOpen)}
                    className="text-sm"
                >
                    <Plus className="w-4 h-4 mr-1" />
                    Add Claim
                </Button>
            </div>

            {/* Add Claim Form */}
            {isFormOpen && (
                <Card className="border-blue-200 bg-blue-50/50">
                    <CardContent className="pt-4">
                        <form onSubmit={handleSubmit(onSubmit)} className="space-y-3">
                            <Textarea
                                placeholder="What is being claimed? (e.g., 'Agents failed to identify themselves')"
                                {...register('statement', { required: true })}
                                className="bg-white"
                            />
                            <div className="grid grid-cols-2 gap-3">
                                <div>
                                    <label className="text-xs text-slate-500 mb-1 block">Initial Confidence (1-10)</label>
                                    <Input
                                        type="number"
                                        min="1"
                                        max="10"
                                        defaultValue="5"
                                        {...register('confidence_score')}
                                        className="bg-white"
                                    />
                                </div>
                                <div>
                                    <label className="text-xs text-slate-500 mb-1 block">Status</label>
                                    <select
                                        {...register('verification_status')}
                                        className="flex h-10 w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm"
                                    >
                                        <option value="unverified">Unverified</option>
                                        <option value="supported">Supported</option>
                                        <option value="contradicted">Contradicted</option>
                                    </select>
                                </div>
                            </div>
                            <div className="flex gap-2">
                                <Button type="submit" size="sm" disabled={createClaimMutation.isPending}>
                                    {createClaimMutation.isPending ? 'Adding...' : 'Add Claim'}
                                </Button>
                                <Button type="button" variant="ghost" size="sm" onClick={() => setIsFormOpen(false)}>
                                    Cancel
                                </Button>
                            </div>
                        </form>
                    </CardContent>
                </Card>
            )}

            {/* Claims List */}
            <div className="space-y-2">
                {claims.length === 0 ? (
                    <p className="text-sm text-slate-500 italic">No claims documented yet.</p>
                ) : (
                    claims.map((claim: Claim) => (
                        <div
                            key={claim.id}
                            className="p-3 bg-white border border-slate-200 rounded-lg hover:border-slate-300 transition-colors"
                        >
                            <div className="flex items-start gap-3">
                                <div className="mt-0.5">
                                    {getStatusIcon(claim.verification_status)}
                                </div>
                                <div className="flex-1 min-w-0">
                                    <p className="text-sm text-slate-900">{claim.statement}</p>
                                    <div className="flex items-center gap-3 mt-2">
                                        {/* Confidence bar */}
                                        <div className="flex items-center gap-2">
                                            <span className="text-xs text-slate-500">Confidence:</span>
                                            <div className="w-20 h-2 bg-slate-200 rounded-full overflow-hidden">
                                                <div
                                                    className={`h-full ${getConfidenceColor(claim.confidence_score)} transition-all`}
                                                    style={{ width: `${claim.confidence_score * 10}%` }}
                                                />
                                            </div>
                                            <span className="text-xs font-medium text-slate-700">{claim.confidence_score}/10</span>
                                        </div>

                                        {/* Status badge */}
                                        <span className={`text-xs px-2 py-0.5 rounded-full ${claim.verification_status === 'supported' ? 'bg-green-100 text-green-700' :
                                            claim.verification_status === 'contradicted' ? 'bg-red-100 text-red-700' :
                                                'bg-amber-100 text-amber-700'
                                            }`}>
                                            {getStatusLabel(claim.verification_status)}
                                        </span>
                                    </div>
                                </div>

                                {/* Quick actions */}
                                <div className="flex gap-1">
                                    <Button
                                        variant="ghost"
                                        size="sm"
                                        className="h-7 w-7 p-0 text-green-600 hover:bg-green-50"
                                        onClick={() => handleStatusChange(claim, 'supported')}
                                        title="Mark as supported"
                                    >
                                        <CheckCircle className="w-4 h-4" />
                                    </Button>
                                    <Button
                                        variant="ghost"
                                        size="sm"
                                        className="h-7 w-7 p-0 text-red-600 hover:bg-red-50"
                                        onClick={() => handleStatusChange(claim, 'contradicted')}
                                        title="Mark as contradicted"
                                    >
                                        <AlertCircle className="w-4 h-4" />
                                    </Button>
                                </div>
                            </div>
                        </div>
                    ))
                )}
            </div>
        </div>
    );
}
