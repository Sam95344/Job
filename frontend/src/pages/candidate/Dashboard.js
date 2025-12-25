import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import axiosInstance from '@/lib/axios';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Briefcase, FileText, Bookmark, User } from 'lucide-react';
import { toast } from 'sonner';

export default function CandidateDashboard() {
  const { user } = useAuth();
  const [stats, setStats] = useState({
    applications: 0,
    savedJobs: 0
  });

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const [appsRes, savedRes] = await Promise.all([
        axiosInstance.get('/applications/my-applications'),
        axiosInstance.get('/applications/saved-jobs')
      ]);
      setStats({
        applications: appsRes.data.applications.length,
        savedJobs: savedRes.data.jobs.length
      });
    } catch (error) {
      console.error('Failed to fetch stats');
    }
  };

  return (
    <div className="min-h-screen py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto">
        <div className="mb-8">
          <h1 className="text-4xl font-heading font-bold text-foreground mb-2" data-testid="dashboard-title">
            Welcome back, {user?.full_name}!
          </h1>
          <p className="text-lg text-muted-foreground">Manage your job search</p>
        </div>

        <div className="grid md:grid-cols-3 gap-6 mb-8">
          <Card>
            <CardContent className="p-6 flex items-center space-x-4">
              <div className="p-3 rounded-md bg-primary/10">
                <FileText className="h-8 w-8 text-primary" />
              </div>
              <div>
                <p className="text-3xl font-bold">{stats.applications}</p>
                <p className="text-sm text-muted-foreground">Applications</p>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-6 flex items-center space-x-4">
              <div className="p-3 rounded-md bg-accent/10">
                <Bookmark className="h-8 w-8 text-accent" />
              </div>
              <div>
                <p className="text-3xl font-bold">{stats.savedJobs}</p>
                <p className="text-sm text-muted-foreground">Saved Jobs</p>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-6 flex items-center space-x-4">
              <div className="p-3 rounded-md bg-primary/10">
                <User className="h-8 w-8 text-primary" />
              </div>
              <div>
                <p className="text-sm text-muted-foreground mb-1">Profile</p>
                <Link to="/candidate/profile">
                  <Button variant="link" className="p-0 h-auto" data-testid="edit-profile-link">
                    Edit Profile
                  </Button>
                </Link>
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="grid md:grid-cols-2 gap-6">
          <Card>
            <CardHeader>
              <CardTitle>Quick Actions</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <Link to="/jobs">
                <Button className="w-full justify-start" variant="outline" data-testid="browse-jobs-button">
                  <Briefcase className="mr-2 h-4 w-4" />
                  Browse Jobs
                </Button>
              </Link>
              <Link to="/candidate/applications">
                <Button className="w-full justify-start" variant="outline" data-testid="my-applications-button">
                  <FileText className="mr-2 h-4 w-4" />
                  My Applications
                </Button>
              </Link>
              <Link to="/candidate/profile">
                <Button className="w-full justify-start" variant="outline">
                  <User className="mr-2 h-4 w-4" />
                  Update Profile
                </Button>
              </Link>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Profile Completion</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted-foreground mb-4">
                {user?.profile_completed
                  ? 'Your profile is complete! Keep it updated for better opportunities.'
                  : 'Complete your profile to increase your chances of getting hired.'}
              </p>
              {!user?.profile_completed && (
                <Link to="/candidate/profile">
                  <Button>Complete Profile</Button>
                </Link>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}