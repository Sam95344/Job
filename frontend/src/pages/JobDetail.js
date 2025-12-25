import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import axiosInstance from '@/lib/axios';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { MapPin, DollarSign, Briefcase, Clock, Building2, Users, Bookmark } from 'lucide-react';
import { toast } from 'sonner';

export default function JobDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [job, setJob] = useState(null);
  const [loading, setLoading] = useState(true);
  const [applying, setApplying] = useState(false);
  const [hasApplied, setHasApplied] = useState(false);

  useEffect(() => {
    fetchJob();
    if (user?.role === 'candidate') {
      checkApplicationStatus();
    }
  }, [id]);

  const fetchJob = async () => {
    try {
      const response = await axiosInstance.get(`/jobs/${id}`);
      setJob(response.data);
    } catch (error) {
      toast.error('Failed to load job details');
    } finally {
      setLoading(false);
    }
  };

  const checkApplicationStatus = async () => {
    try {
      const response = await axiosInstance.get('/applications/my-applications');
      const applied = response.data.applications.some(app => app.job_id === id);
      setHasApplied(applied);
    } catch (error) {
      console.error('Failed to check application status');
    }
  };

  const handleApply = async () => {
    if (!user) {
      toast.error('Please login to apply');
      navigate('/login');
      return;
    }

    if (user.role !== 'candidate') {
      toast.error('Only candidates can apply for jobs');
      return;
    }

    setApplying(true);
    try {
      await axiosInstance.post('/applications', { job_id: id });
      toast.success('Application submitted successfully!');
      setHasApplied(true);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to apply');
    } finally {
      setApplying(false);
    }
  };

  const handleSaveJob = async () => {
    if (!user) {
      toast.error('Please login to save jobs');
      navigate('/login');
      return;
    }

    try {
      await axiosInstance.post(`/applications/save-job/${id}`);
      toast.success('Job saved successfully!');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save job');
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
      </div>
    );
  }

  if (!job) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <p>Job not found</p>
      </div>
    );
  }

  const getJobTypeColor = (type) => {
    const colors = {
      'full-time': 'bg-green-500/10 text-green-700 dark:text-green-400',
      'part-time': 'bg-blue-500/10 text-blue-700 dark:text-blue-400',
      'internship': 'bg-purple-500/10 text-purple-700 dark:text-purple-400',
      'contract': 'bg-orange-500/10 text-orange-700 dark:text-orange-400'
    };
    return colors[type] || 'bg-gray-500/10 text-gray-700 dark:text-gray-400';
  };

  return (
    <div className="min-h-screen py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-5xl mx-auto">
        <Card>
          <CardContent className="p-8">
            {/* Header */}
            <div className="flex justify-between items-start mb-6">
              <div>
                <h1 className="text-3xl font-heading font-bold text-foreground mb-2">
                  {job.title}
                </h1>
                <div className="flex items-center text-lg text-muted-foreground mb-4">
                  <Building2 className="h-5 w-5 mr-2" />
                  {job.company_name}
                </div>
              </div>
              <Badge className={getJobTypeColor(job.job_type)}>
                {job.job_type}
              </Badge>
            </div>

            {/* Quick Info */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
              <div className="flex items-center text-muted-foreground">
                <MapPin className="h-5 w-5 mr-2" />
                <span>{job.location}</span>
              </div>
              {job.salary_min && job.salary_max && (
                <div className="flex items-center text-muted-foreground">
                  <DollarSign className="h-5 w-5 mr-2" />
                  <span>${job.salary_min.toLocaleString()} - ${job.salary_max.toLocaleString()}</span>
                </div>
              )}
              {job.experience_required && (
                <div className="flex items-center text-muted-foreground">
                  <Briefcase className="h-5 w-5 mr-2" />
                  <span>{job.experience_required}</span>
                </div>
              )}
              <div className="flex items-center text-muted-foreground">
                <Users className="h-5 w-5 mr-2" />
                <span>{job.openings} openings</span>
              </div>
            </div>

            {/* Actions */}
            <div className="flex gap-4 mb-8">
              {user?.role === 'candidate' && (
                <>
                  <Button
                    onClick={handleApply}
                    disabled={applying || hasApplied}
                    size="lg"
                    data-testid="apply-job-button"
                  >
                    {hasApplied ? 'Already Applied' : applying ? 'Applying...' : 'Apply Now'}
                  </Button>
                  <Button
                    onClick={handleSaveJob}
                    variant="outline"
                    size="lg"
                    data-testid="save-job-button"
                  >
                    <Bookmark className="mr-2 h-4 w-4" />
                    Save Job
                  </Button>
                </>
              )}
              {!user && (
                <Button onClick={() => navigate('/login')} size="lg">
                  Login to Apply
                </Button>
              )}
            </div>

            {/* Description */}
            <div className="space-y-6">
              <div>
                <h2 className="text-xl font-heading font-semibold text-foreground mb-3">
                  Job Description
                </h2>
                <p className="text-muted-foreground whitespace-pre-wrap">
                  {job.description}
                </p>
              </div>

              {/* Skills */}
              <div>
                <h2 className="text-xl font-heading font-semibold text-foreground mb-3">
                  Required Skills
                </h2>
                <div className="flex flex-wrap gap-2">
                  {job.skills_required.map((skill, idx) => (
                    <Badge key={idx} variant="outline">
                      {skill}
                    </Badge>
                  ))}
                </div>
              </div>

              {/* Additional Info */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-6 border-t">
                <div>
                  <p className="text-sm text-muted-foreground mb-1">Category</p>
                  <p className="font-semibold">{job.category}</p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground mb-1">Last Date to Apply</p>
                  <p className="font-semibold">{new Date(job.last_date).toLocaleDateString()}</p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground mb-1">Posted On</p>
                  <p className="font-semibold">{new Date(job.created_at).toLocaleDateString()}</p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground mb-1">Applicants</p>
                  <p className="font-semibold">{job.applicants_count} applied</p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}