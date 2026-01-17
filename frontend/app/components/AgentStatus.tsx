"use client";

import React from 'react';

interface AgentStatusProps {
  logs: string[];
}

export const AgentStatus: React.FC<AgentStatusProps> = ({ logs }) => {
  return (
    <div className="bg-gray-800 p-4 rounded-lg shadow-lg">
      <h2 className="text-xl font-bold mb-4 text-white">Agent Activity</h2>
      <div className="h-64 overflow-y-auto font-mono text-sm text-green-400 bg-black p-4 rounded border border-gray-700">
        {logs.length === 0 ? (
          <p className="text-gray-500">Ready to start...</p>
        ) : (
          logs.map((log, index) => (
            <div key={index} className="mb-1">
              {log}
            </div>
          ))
        )}
      </div>
    </div>
  );
};
