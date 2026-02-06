import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { FileText, Send, Clock, RefreshCw, CheckCircle2, AlertCircle, Timer } from 'lucide-react';
import api from '../lib/api';
import { Button } from './ui/button';
import { Card, CardHeader, CardTitle, CardContent } from './ui/card';
import { cn } from '../lib/utils';
import { format, differenceInDays, differenceInHours, isPast } from 'date-fns';

interface Action {
    id: number;
    title: string;
    status: string;
    due_date?: string;
    generated_content?: string;
}

interface ActionListProps {
    incidentId: number;
}

const getStatusConfig = (status: string) => {
    switch (status) {
        case 'completed':
            return { icon: CheckCircle2, bg: 'bg-green-50', text: 'text-green-700', border: 'border-green-200' };
        case 'pending':
            return { icon: AlertCircle, bg: 'bg-amber-50', text: 'text-amber-700', border: 'border-amber-200' };
        default:
            return { icon: FileText, bg: 'bg-slate-50', text: 'text-slate-600', border: 'border-slate-200' };
    }
};

const getDeadlineInfo = (dueDate: string) => {
    const due = new Date(dueDate);
    const now = new Date();
    const daysUntil = differenceInDays(due, now);
    const hoursUntil = differenceInHours(due, now);

    if (isPast(due)) {
        return {
            text: 'OVERDUE',
            color: 'text-red-600 bg-red-100',
            urgency: 0
        };
    } else if (daysUntil < 1) {
        return {
            text: `${hoursUntil}h left`,
            color: 'text-red-600 bg-red-100',
            urgency: 1
        };
    } else if (daysUntil <= 3) {
        return {
            text: `${daysUntil}d left`,
            color: 'text-amber-600 bg-amber-100',
            urgency: 2
        };
    } else if (daysUntil <= 5) {
        return {
            text: `${daysUntil}d left`,
            color: 'text-yellow-600 bg-yellow-100',
            urgency: 3
        };
    } else {
        return {
            text: `${daysUntil}d left`,
            color: 'text-green-600 bg-green-100',
            urgency: 4
        };
    }
};

export function ActionList({ incidentId }: ActionListProps) {
    const queryClient = useQueryClient();

    const { data: actions, isLoading } = useQuery({
        queryKey: ['actions', incidentId],
        queryFn: async () => {
            const res = await api.get(`/actions/?incident_id=${incidentId}`);
            return res.data;
        }
    });

    const generateActionMutation = useMutation({
        mutationFn: async () => {
            return await api.post(`/actions/generate/${incidentId}`);
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['actions', incidentId] });
        }
    });

    // Sort actions by urgency (overdue first, then by days remaining)
    const sortedActions = actions?.slice().sort((a: Action, b: Action) => {
        if (a.status === 'completed' && b.status !== 'completed') return 1;
        if (b.status === 'completed' && a.status !== 'completed') return -1;
        if (!a.due_date) return 1;
        if (!b.due_date) return -1;
        return new Date(a.due_date).getTime() - new Date(b.due_date).getTime();
    });

    return (
        <Card>
            <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                    <CardTitle className="text-base font-semibold">Action Queue</CardTitle>
                    <Button
                        variant="ghost"
                        size="sm"
                        className="h-8 w-8 p-0"
                        onClick={() => generateActionMutation.mutate()}
                        disabled={generateActionMutation.isPending || isLoading}
                        title="Refresh actions"
                    >
                        <RefreshCw className={cn("w-4 h-4", generateActionMutation.isPending && "animate-spin")} />
                    </Button>
                </div>
            </CardHeader>
            <CardContent className="pt-0">
                {isLoading ? (
                    <div className="text-sm text-slate-500 text-center py-6">Loading actions...</div>
                ) : sortedActions?.length === 0 ? (
                    <div className="text-center py-6">
                        <p className="text-sm text-slate-500 mb-2">No actions yet</p>
                        <Button
                            variant="outline"
                            size="sm"
                            onClick={() => generateActionMutation.mutate()}
                        >
                            Generate Action Plan
                        </Button>
                    </div>
                ) : (
                    <div className="space-y-3">
                        {sortedActions?.map((action: Action) => {
                            const config = getStatusConfig(action.status);
                            const StatusIcon = config.icon;
                            const deadline = action.due_date ? getDeadlineInfo(action.due_date) : null;

                            return (
                                <div
                                    key={action.id}
                                    className={cn(
                                        "rounded-lg border p-3",
                                        config.bg, config.border
                                    )}
                                >
                                    {/* Header row */}
                                    <div className="flex items-start gap-2 mb-2">
                                        <StatusIcon className={cn("w-4 h-4 mt-0.5 shrink-0", config.text)} />
                                        <div className="flex-1 min-w-0">
                                            <h4 className="font-medium text-sm text-slate-900 leading-tight">
                                                {action.title}
                                            </h4>
                                        </div>
                                        <span className={cn(
                                            "text-xs px-2 py-0.5 rounded-full capitalize font-medium shrink-0",
                                            config.bg, config.text
                                        )}>
                                            {action.status}
                                        </span>
                                    </div>

                                    {/* Content preview */}
                                    {action.generated_content && (
                                        <div className="bg-white/60 p-2 rounded text-xs text-slate-600 leading-relaxed mb-2 max-h-20 overflow-y-auto">
                                            {action.generated_content}
                                        </div>
                                    )}

                                    {/* Footer row with countdown */}
                                    <div className="flex items-center justify-between gap-2">
                                        {action.due_date && deadline ? (
                                            <div className="flex items-center gap-2">
                                                <div className="flex items-center text-xs text-slate-500">
                                                    <Clock className="w-3 h-3 mr-1 shrink-0" />
                                                    <span>{format(new Date(action.due_date), "MMM d")}</span>
                                                </div>
                                                {action.status !== 'completed' && (
                                                    <span className={cn(
                                                        "flex items-center text-xs px-2 py-0.5 rounded-full font-semibold",
                                                        deadline.color
                                                    )}>
                                                        <Timer className="w-3 h-3 mr-1" />
                                                        {deadline.text}
                                                    </span>
                                                )}
                                            </div>
                                        ) : (
                                            <div />
                                        )}
                                        {action.status !== 'completed' && (
                                            <Button size="sm" className="h-7 text-xs shrink-0">
                                                <Send className="w-3 h-3 mr-1" />
                                                Send
                                            </Button>
                                        )}
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                )}
            </CardContent>
        </Card>
    );
}
