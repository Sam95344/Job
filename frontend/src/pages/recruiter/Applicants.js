import React from 'react';
import { Card, CardContent } from '@/components/ui/card';

export default function Applicants() {
  return (
    <div className="min-h-screen py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-4xl font-heading font-bold text-foreground mb-8">
          Job Applicants
        </h1>
        <Card>
          <CardContent className="p-12 text-center">
            <p className="text-muted-foreground">Applicant management feature coming soon</p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}