import { useQuery } from '@tanstack/react-query';
import { CheckCircle2, AlertTriangle, HelpCircle, AlertCircle, Clock } from 'lucide-react';
import api from '../lib/api';
import { Card, CardHeader, CardTitle, CardContent } from './ui/card';
import { cn } from '../lib/utils';
import { differenceInDays, isPast } from 'date-fns';

interface CasePulseProps {
    incidentId: number;
}

interface Claim {
    id: number;
    statement: string;
    confidence_score: number;
    verification_status: string;
}

interface Action {
    id: number;
    title: string;
    status: string;
    due_date?: string;
}

export function CasePulse({ incidentId }: CasePulseProps) {
    const { data: incident, isLoading } = useQuery({
        queryKey: ['incident', incidentId],
        queryFn: async () => {
            const res = await api.get(`/incidents/${incidentId}`);
            return res.data;
        }
    });

    const { data: actions } = useQuery({
        queryKey: ['actions', incidentId],
        queryFn: async () => {
            const res = await api.get(`/actions/?incident_id=${incidentId}`);
            return res.data;
        }
    });

    if (isLoading) {
        return <div className="text-sm text-slate-500">Loading case pulse...</div>;
    }

    const claims = incident?.claims || [];
    const confirmedClaims = claims.filter((c: Claim) =>
        c.verification_status === 'supported' && c.confidence_score >= 7
    );
    const unverifiedClaims = claims.filter((c: Claim) =>
        c.verification_status === 'unverified'
    );
    const contradictedClaims = claims.filter((c: Claim) =>
        c.verification_status === 'contradicted'
    );

    // Get urgent actions (due within 7 days or overdue)
    const urgentActions = (actions || [])
        .filter((a: Action) => {
            if (a.status === 'completed' || !a.due_date) return false;
            const daysUntil = differenceInDays(new Date(a.due_date), new Date());
            return daysUntil <= 7 || isPast(new Date(a.due_date));
        })
        .sort((a: Action, b: Action) => {
            if (!a.due_date) return 1;
            if (!b.due_date) return -1;
            return new Date(a.due_date).getTime() - new Date(b.due_date).getTime();
        })
        .slice(0, 5);

    return (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
            {/* Confirmed Claims */}
            <Card className="border-green-200 bg-gradient-to-br from-green-50 to-green-100/50">
                <CardHeader className="pb-2">
                    <CardTitle className="text-sm font-medium text-green-800 flex items-center gap-2">
                        <CheckCircle2 className="w-4 h-4" />
                        Confirmed Claims
                    </CardTitle>
                </CardHeader>
                <CardContent>
                    <div className="text-3xl font-bold text-green-700 mb-2">
                        {confirmedClaims.length}
                    </div>
                    {confirmedClaims.length > 0 ? (
                        <ul className="text-xs text-green-700 space-y-1">
                            {confirmedClaims.slice(0, 3).map((c: Claim) => (
                                <li key={c.id} className="truncate">
                                    • {c.statement}
                                </li>
                            ))}
                            {confirmedClaims.length > 3 && (
                                <li className="text-green-600 italic">
                                    +{confirmedClaims.length - 3} more
                                </li>
                            )}
                        </ul>
                    ) : (
                        <p className="text-xs text-green-600 italic">
                            No confirmed claims yet
                        </p>
                    )}
                </CardContent>
            </Card>

            {/* Needing Attention */}
            <Card className="border-amber-200 bg-gradient-to-br from-amber-50 to-amber-100/50">
                <CardHeader className="pb-2">
                    <CardTitle className="text-sm font-medium text-amber-800 flex items-center gap-2">
                        <HelpCircle className="w-4 h-4" />
                        Needing Verification
                    </CardTitle>
                </CardHeader>
                <CardContent>
                    <div className="text-3xl font-bold text-amber-700 mb-2">
                        {unverifiedClaims.length}
                    </div>
                    {unverifiedClaims.length > 0 ? (
                        <ul className="text-xs text-amber-700 space-y-1">
                            {unverifiedClaims.slice(0, 3).map((c: Claim) => (
                                <li key={c.id} className="truncate">
                                    • {c.statement}
                                </li>
                            ))}
                            {unverifiedClaims.length > 3 && (
                                <li className="text-amber-600 italic">
                                    +{unverifiedClaims.length - 3} more
                                </li>
                            )}
                        </ul>
                    ) : (
                        <p className="text-xs text-amber-600 italic">
                            All claims verified ✓
                        </p>
                    )}
                </CardContent>
            </Card>

            {/* Issues / Contradicted */}
            <Card className={cn(
                "border-red-200",
                contradictedClaims.length > 0
                    ? "bg-gradient-to-br from-red-50 to-red-100/50"
                    : "bg-gradient-to-br from-slate-50 to-slate-100/50"
            )}>
                <CardHeader className="pb-2">
                    <CardTitle className={cn(
                        "text-sm font-medium flex items-center gap-2",
                        contradictedClaims.length > 0 ? "text-red-800" : "text-slate-600"
                    )}>
                        <AlertTriangle className="w-4 h-4" />
                        Flagged Issues
                    </CardTitle>
                </CardHeader>
                <CardContent>
                    <div className={cn(
                        "text-3xl font-bold mb-2",
                        contradictedClaims.length > 0 ? "text-red-700" : "text-slate-500"
                    )}>
                        {contradictedClaims.length}
                    </div>
                    {contradictedClaims.length > 0 ? (
                        <ul className="text-xs text-red-700 space-y-1">
                            {contradictedClaims.slice(0, 3).map((c: Claim) => (
                                <li key={c.id} className="truncate">
                                    • {c.statement}
                                </li>
                            ))}
                        </ul>
                    ) : (
                        <p className="text-xs text-slate-500 italic">
                            No contradictions found
                        </p>
                    )}
                </CardContent>
            </Card>

            {/* Urgent Actions - Full width */}
            {urgentActions.length > 0 && (
                <Card className="md:col-span-3 border-blue-200 bg-gradient-to-br from-blue-50 to-blue-100/50">
                    <CardHeader className="pb-2">
                        <CardTitle className="text-sm font-medium text-blue-800 flex items-center gap-2">
                            <Clock className="w-4 h-4" />
                            Upcoming Deadlines
                        </CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
                            {urgentActions.map((action: Action) => {
                                const daysUntil = action.due_date
                                    ? differenceInDays(new Date(action.due_date), new Date())
                                    : null;
                                const isOverdue = action.due_date && isPast(new Date(action.due_date));

                                return (
                                    <div
                                        key={action.id}
                                        className={cn(
                                            "p-2 rounded-lg text-xs",
                                            isOverdue
                                                ? "bg-red-100 text-red-700 border border-red-200"
                                                : daysUntil !== null && daysUntil <= 3
                                                    ? "bg-amber-100 text-amber-700 border border-amber-200"
                                                    : "bg-white text-blue-700 border border-blue-200"
                                        )}
                                    >
                                        <div className="font-medium truncate">{action.title}</div>
                                        <div className="mt-1 flex items-center gap-1">
                                            <AlertCircle className="w-3 h-3" />
                                            {isOverdue
                                                ? "OVERDUE"
                                                : `${daysUntil}d left`
                                            }
                                        </div>
                                    </div>
                                );
                            })}
                        </div>
                    </CardContent>
                </Card>
            )}
        </div>
    );
}
