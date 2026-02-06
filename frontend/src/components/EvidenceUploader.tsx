import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, X, FileText, CheckCircle, AlertCircle } from 'lucide-react';
import api from '../lib/api';
import { Button } from './ui/button';
import { Card, CardContent } from './ui/card';
import { cn } from '../lib/utils';

interface EvidenceUploaderProps {
    incidentId: number;
    onUploadComplete?: () => void;
}

export function EvidenceUploader({ incidentId, onUploadComplete }: EvidenceUploaderProps) {
    const [uploading, setUploading] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [success, setSuccess] = useState(false);

    const onDrop = useCallback(async (acceptedFiles: File[]) => {
        setError(null);
        setSuccess(false);

        if (acceptedFiles.length === 0) return;

        const file = acceptedFiles[0];
        const formData = new FormData();
        formData.append('file', file);

        setUploading(true);

        try {
            await api.post(`/evidence/upload/${incidentId}`, formData, {
                headers: {
                    'Content-Type': 'multipart/form-data',
                },
            });
            setSuccess(true);
            if (onUploadComplete) onUploadComplete();
        } catch (err) {
            console.error(err);
            setError("Failed to upload evidence. Please try again.");
        } finally {
            setUploading(false);
        }
    }, [incidentId, onUploadComplete]);

    const { getRootProps, getInputProps, isDragActive } = useDropzone({ onDrop });

    return (
        <Card className='border-dashed'>
            <CardContent className="p-6">
                <div {...getRootProps()} className={cn(
                    "flex flex-col items-center justify-center p-8 text-center cursor-pointer transition-colors rounded-md",
                    isDragActive ? "bg-slate-100/50" : "hover:bg-slate-50"
                )}>
                    <input {...getInputProps()} />

                    {uploading ? (
                        <div className="animate-spin mb-4 text-slate-500">
                            <Upload size={32} />
                        </div>
                    ) : success ? (
                        <div className="mb-4 text-green-500">
                            <CheckCircle size={32} />
                        </div>
                    ) : error ? (
                        <div className="mb-4 text-red-500">
                            <AlertCircle size={32} />
                        </div>
                    ) : (
                        <div className="mb-4 p-3 bg-slate-100 rounded-full">
                            <Upload className="h-6 w-6 text-slate-600" />
                        </div>
                    )}

                    <div className="space-y-1">
                        <p className="text-sm font-medium text-slate-900">
                            {uploading ? "Uploading..." : success ? "Upload Complete!" : "Click to upload or drag and drop"}
                        </p>
                        <p className="text-xs text-slate-500">
                            {error ? error : "Images, Video, Audio or Documents"}
                        </p>
                    </div>
                </div>
            </CardContent>
        </Card>
    );
}
