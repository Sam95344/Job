import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import axiosInstance from '@/lib/axios';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Briefcase, Users, FileText, TrendingUp } from 'lucide-react';
import { toast } from 'sonner';

export default function RecruiterDashboard() {
  const [stats, setStats] = useState({
    totalJobs: 0,
    totalApplications: 0
  });

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const response = await axiosInstance.get('/jobs/recruiter/my-jobs');
      const jobs = response.data.jobs;
      setStats({
        totalJobs: jobs.length,
        totalApplications: jobs.reduce((sum, job) => sum + job.applicants_count, 0)
      });
    } catch (error) {
      console.error('Failed to fetch stats');
    }
  };

  return (
    <div className="min-h-screen py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto">
        <div className="mb-8">
          <h1 className="text-4xl font-heading font-bold text-foreground mb-2">
            Recruiter Dashboard
          </h1>
          <p className="text-lg text-muted-foreground">Manage your job postings</p>
        </div>

        <div className="grid md:grid-cols-2 gap-6 mb-8">
          <Card>
            <CardContent className="p-6 flex items-center space-x-4">
              <div className="p-3 rounded-md bg-primary/10">
                <Briefcase className="h-8 w-8 text-primary" />
              </div>
              <div>
                <p className="text-3xl font-bold">{stats.totalJobs}</p>
                <p className="text-sm text-muted-foreground">Active Jobs</p>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-6 flex items-center space-x-4">
              <div className="p-3 rounded-md bg-accent/10">
                <Users className="h-8 w-8 text-accent" />
              </div>
              <div>
                <p className="text-3xl font-bold">{stats.totalApplications}</p>
                <p className="text-sm text-muted-foreground">Total Applications</p>
              </div>
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Quick Actions</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <Link to="/recruiter/post-job">
              <Button className="w-full justify-start" data-testid="post-job-button">
                <Briefcase className="mr-2 h-4 w-4" />
                Post a Job
              </Button>
            </Link>
            <Link to="/recruiter/jobs">
              <Button className="w-full justify-start" variant="outline" data-testid="manage-jobs-button">
                <FileText className="mr-2 h-4 w-4" />
                Manage Jobs
              </Button>
            </Link>
            <Link to="/profile/company">
              <Button className="w-full justify-start" variant="outline">
                <TrendingUp className="mr-2 h-4 w-4" />
                Company Profile
              </Button>
            </Link>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}