import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axiosInstance from '@/lib/axios';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Briefcase, Users, Trash2 } from 'lucide-react';
import { toast } from 'sonner';

export default function ManageJobs() {
  const navigate = useNavigate();
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchJobs();
  }, []);

  const fetchJobs = async () => {
    try {
      const response = await axiosInstance.get('/jobs/recruiter/my-jobs');
      setJobs(response.data.jobs);
    } catch (error) {
      toast.error('Failed to fetch jobs');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (jobId) => {
    if (!window.confirm('Are you sure you want to delete this job?')) return;

    try {
      await axiosInstance.delete(`/jobs/${jobId}`);
      toast.success('Job deleted successfully');
      fetchJobs();
    } catch (error) {
      toast.error('Failed to delete job');
    }
  };

  const getStatusColor = (status) => {
    const colors = {
      pending: 'bg-yellow-500/10 text-yellow-700 dark:text-yellow-400',
      approved: 'bg-green-500/10 text-green-700 dark:text-green-400',
      rejected: 'bg-red-500/10 text-red-700 dark:text-red-400'
    };
    return colors[status] || colors.pending;
  };

  return (
    <div className="min-h-screen py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-4xl font-heading font-bold text-foreground mb-2">
              Manage Jobs
            </h1>
            <p className="text-lg text-muted-foreground">View and manage your job postings</p>
          </div>
          <Button onClick={() => navigate('/recruiter/post-job')} data-testid="post-new-job-button">
            Post New Job
          </Button>
        </div>

        {loading ? (
          <div className="flex justify-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
          </div>
        ) : jobs.length === 0 ? (
          <Card>
            <CardContent className="p-12 text-center">
              <Briefcase className="h-16 w-16 mx-auto text-muted-foreground mb-4" />
              <h3 className="text-xl font-heading font-semibold mb-2">No jobs posted yet</h3>
              <p className="text-muted-foreground mb-6">Start by posting your first job</p>
              <Button onClick={() => navigate('/recruiter/post-job')}>Post a Job</Button>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            {jobs.map((job) => (
              <Card key={job.id} className="hover:shadow-md transition-shadow">
                <CardContent className="p-6">
                  <div className="flex justify-between items-start">
                    <div className="flex-1">
                      <div className="flex items-start justify-between mb-2">
                        <h3 className="text-xl font-heading font-semibold text-foreground">
                          {job.title}
                        </h3>
                        <Badge className={getStatusColor(job.status)}>
                          {job.status}
                        </Badge>
                      </div>

                      <div className="flex gap-4 text-sm text-muted-foreground mb-4">
                        <span>{job.location}</span>
                        <span>•</span>
                        <span>{job.job_type}</span>
                        <span>•</span>
                        <span>{job.applicants_count} applicants</span>
                      </div>

                      <div className="flex gap-2">
                        <Button
                          onClick={() => navigate(`/recruiter/applicants/${job.id}`)}
                          size="sm"
                          data-testid={`view-applicants-${job.id}`}
                        >
                          <Users className="mr-2 h-4 w-4" />
                          View Applicants
                        </Button>
                        <Button
                          onClick={() => handleDelete(job.id)}
                          size="sm"
                          variant="destructive"
                          data-testid={`delete-job-${job.id}`}
                        >
                          <Trash2 className="mr-2 h-4 w-4" />
                          Delete
                        </Button>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}