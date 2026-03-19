import React, { useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { Download, Calendar, Users, FileText, Clock } from 'lucide-react';
import RadiologyOrders from './RadiologyOrders';
import RadiologyWorklist from './RadiologyWorklist';
import RadiologyReports from './RadiologyReports';

const RadiologyDashboard: React.FC = () => {
  const [activeTab, setActiveTab] = useState('overview');

  // Mock data for charts
  const modalityData = [
    { name: 'CT', value: 45 },
    { name: 'MRI', value: 30 },
    { name: 'X-Ray', value: 15 },
    { name: 'US', value: 8 },
    { name: 'Other', value: 2 }
  ];

  const statusData = [
    { name: 'Scheduled', value: 25 },
    { name: 'In Progress', value: 15 },
    { name: 'Completed', value: 45 },
    { name: 'Cancelled', value: 5 }
  ];

  const dailyStats = [
    { date: 'Mar 1', studies: 12, reports: 8 },
    { date: 'Mar 2', studies: 15, reports: 10 },
    { date: 'Mar 3', studies: 18, reports: 12 },
    { date: 'Mar 4', studies: 14, reports: 9 },
    { date: 'Mar 5', studies: 16, reports: 11 }
  ];

  const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884D8'];

  const statsCards = [
    {
      title: 'Total Studies Today',
      value: '16',
      description: '+2 from yesterday',
      icon: Calendar,
      color: 'blue'
    },
    {
      title: 'Active Patients',
      value: '8',
      description: 'Currently in progress',
      icon: Users,
      color: 'green'
    },
    {
      title: 'Pending Reports',
      value: '5',
      description: 'Waiting for review',
      icon: FileText,
      color: 'orange'
    },
    {
      title: 'Avg Turnaround',
      value: '2.4h',
      description: 'Study to report time',
      icon: Clock,
      color: 'purple'
    }
  ];

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Radiology Dashboard</h1>
          <p className="text-muted-foreground">
            Manage radiology orders, worklist, and reports
          </p>
        </div>
        <Button>
          <Download className="w-4 h-4 mr-2" />
          Export Report
        </Button>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-4">
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="orders">Orders</TabsTrigger>
          <TabsTrigger value="worklist">Worklist</TabsTrigger>
          <TabsTrigger value="reports">Reports</TabsTrigger>
          <TabsTrigger value="pacs">PACS Studies</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          {/* Stats Cards */}
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
            {statsCards.map((card, index) => {
              const IconComponent = card.icon;
              return (
                <Card key={index}>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">{card.title}</CardTitle>
                    <IconComponent className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{card.value}</div>
                    <p className="text-xs text-muted-foreground">{card.description}</p>
                  </CardContent>
                </Card>
              );
            })}
          </div>

          {/* Charts */}
          <div className="grid gap-4 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Studies by Modality</CardTitle>
                <CardDescription>Distribution of today's studies</CardDescription>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={modalityData}
                      cx="50%"
                      cy="50%"
                      labelLine={false}
                      label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                      outerRadius={80}
                      fill="#8884d8"
                      dataKey="value"
                    >
                      {modalityData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Daily Statistics</CardTitle>
                <CardDescription>Studies and reports trend</CardDescription>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={dailyStats}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="date" />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="studies" fill="#0088FE" name="Studies" />
                    <Bar dataKey="reports" fill="#00C49F" name="Reports" />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>

          {/* Recent Activity */}
          <Card>
            <CardHeader>
              <CardTitle>Recent Activity</CardTitle>
              <CardDescription>Latest radiology events</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {[
                  { action: 'Study Completed', patient: 'John Doe', modality: 'CT', time: '2 minutes ago' },
                  { action: 'Report Signed', patient: 'Jane Smith', modality: 'MRI', time: '15 minutes ago' },
                  { action: 'Order Created', patient: 'Bob Johnson', modality: 'X-Ray', time: '1 hour ago' },
                  { action: 'Study Started', patient: 'Alice Brown', modality: 'US', time: '2 hours ago' }
                ].map((activity, index) => (
                  <div key={index} className="flex items-center justify-between">
                    <div className="flex items-center space-x-4">
                      <Badge variant="outline">{activity.modality}</Badge>
                      <div>
                        <p className="text-sm font-medium">{activity.action}</p>
                        <p className="text-sm text-muted-foreground">{activity.patient}</p>
                      </div>
                    </div>
                    <span className="text-sm text-muted-foreground">{activity.time}</span>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="orders">
          <RadiologyOrders />
        </TabsContent>

        <TabsContent value="worklist">
          <RadiologyWorklist />
        </TabsContent>

        <TabsContent value="reports">
          <RadiologyReports />
        </TabsContent>

        <TabsContent value="pacs">
          <Card>
            <CardHeader>
              <CardTitle>PACS Studies</CardTitle>
              <CardDescription>Manage DICOM studies and images</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-8">
                <p className="text-muted-foreground">PACS integration coming soon...</p>
                <Button className="mt-4" variant="outline">
                  Configure PACS Settings
                </Button>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default RadiologyDashboard;