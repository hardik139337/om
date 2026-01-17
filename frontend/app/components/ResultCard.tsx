"use client";

import React from 'react';

interface ResultCardProps {
    result: string | null;
    loading: boolean;
}

export const ResultCard: React.FC<ResultCardProps> = ({ result, loading }) => {
    if (loading) {
        return (
            <div className="bg-gray-800 p-6 rounded-lg shadow-lg text-center animate-pulse">
                <h2 className="text-2xl font-bold text-blue-400 mb-2">Analyzing...</h2>
                <p className="text-gray-400">Agents are researching and trading...</p>
            </div>
        );
    }

    if (!result) return null;

    return (
        <div className="bg-gray-800 p-6 rounded-lg shadow-lg border-l-4 border-green-500">
            <h2 className="text-2xl font-bold text-white mb-4">Trading Recommendation</h2>
            <div className="prose prose-invert max-w-none">
                <p className="whitespace-pre-wrap text-gray-300">{result}</p>
            </div>
        </div>
    );
};
