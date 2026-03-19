import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Plus, Search, FileText, Edit, CheckCircle, Clock } from 'lucide-react';

interface RadiologyReport {
  id: string;
  report_id: string;
  patient_id: string;
  patient_name: string;
  study_instance_uid?: string;
  report_status: string;
  report_type?: string;
  radiologist_id?: string;
  verified_by?: string;
  verified_at?: string;
  created_at: string;
  updated_at: string;
}

const RadiologyReports: React.FC = () => {
  const [reports, setReports] = useState<RadiologyReport[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('');

  useEffect(() => {
    fetchReports();
  }, []);

  const fetchReports = async () => {
    try {
      setLoading(true);
      // Mock data - replace with actual API call
      const mockReports: RadiologyReport[] = [
        {
          id: '1',
          report_id: 'RPT-20250305-001',
          patient_id: 'P001',
          patient_name: 'John Doe',
          study_instance_uid: '1.2.3.4.5.6.7.8.9',
          report_status: 'DRAFT',
          report_type: 'CT Abdomen',
          radiologist_id: 'RAD001',
          created_at: '2025-03-05T10:30:00Z',
          updated_at: '2025-03-05T10:30:00Z'
        },
        {
          id: '2',
          report_id: 'RPT-20250305-002',
          patient_id: 'P002',
          patient_name: 'Jane Smith',
          study_instance_uid: '1.2.3.4.5.6.7.8.10',
          report_status: 'SIGNED',
          report_type: 'MRI Brain',
          radiologist_id: 'RAD002',
          verified_by: 'VER001',
          verified_at: '2025-03-05T11:45:00Z',
          created_at: '2025-03-05T11:00:00Z',
          updated_at: '2025-03-05T11:45:00Z'
        },
        {
          id: '3',
          report_id: 'RPT-20250305-003',
          patient_id: 'P003',
          patient_name: 'Bob Johnson',
          study_instance_uid: '1.2.3.4.5.6.7.8.11',
          report_status: 'VERIFIED',
          report_type: 'X-Ray Chest',
          radiologist_id: 'RAD001',
          verified_by: 'VER002',
          verified_at: '2025-03-05T14:20:00Z',
          created_at: '2025-03-05T13:30:00Z',
          updated_at: '2025-03-05T14:20:00Z'
        }
      ];
      setReports(mockReports);
    } catch (error) {
      console.error('Error fetching reports:', error);
    } finally {
      setLoading(false);
    }
  };

  const filteredReports = reports.filter(report => {
    const matchesSearch = report.patient_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         report.report_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         report.patient_id.toLowerCase().includes(searchTerm.toLowerCase());
    
    const matchesStatus = !statusFilter || report.report_status === statusFilter;
    
    return matchesSearch && matchesStatus;
  });

  const getStatusBadge = (status: string) => {
    const statusConfig = {
      'DRAFT': { variant: 'secondary', label: 'Draft', icon: Edit },
      'SIGNED': { variant: 'default', label: 'Signed', icon: FileText },
      'VERIFIED': { variant: 'success', label: 'Verified', icon: CheckCircle },
      'PENDING': { variant: 'warning', label: 'Pending', icon: Clock }
    };
    
    const config = statusConfig[status as keyof typeof statusConfig] || { variant: 'secondary', label: status, icon: FileText };
    const IconComponent = config.icon;
    
    return (
      <Badge variant={config.variant as any}>
        <IconComponent className="w-3 h-3 mr-1" />
        {config.label}
      </Badge>
    );
  };

  const handleSignReport = async (reportId: string) => {
    try {
      // Mock API call - replace with actual implementation
      setReports(prev => 
        prev.map(report => 
          report.id === reportId ? { ...report, report_status: 'SIGNED' } : report
        )
      );
    } catch (error) {
      console.error('Error signing report:', error);
    }
  };

  const handleVerifyReport = async (reportId: string) => {
    try {
      // Mock API call - replace with actual implementation
      setReports(prev => 
        prev.map(report => 
          report.id === reportId ? { 
            ...report, 
            report_status: 'VERIFIED',
            verified_by: 'Current User',
            verified_at: new Date().toISOString()
          } : report
        )
      );
    } catch (error) {
      console.error('Error verifying report:', error);
    }
  };

  if (loading) {
    return (
      <Card>
        <CardContent className="p-6">
          <div className="text-center">Loading reports...</div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex justify-between items-center">
          <div>
            <CardTitle>Radiology Reports</CardTitle>
            <CardDescription>
              Manage and view radiology reports
            </CardDescription>
          </div>
          <Button>
            <Plus className="w-4 h-4 mr-2" />
            New Report
          </Button>
        </div>
      </CardHeader>
      
      <CardContent>
        <div className="flex gap-4 mb-6">
          <div className="flex-1">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500 w-4 h-4" />
              <Input
                placeholder="Search by patient name, report ID, or patient ID..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10"
              />
            </div>
          </div>
          
          <Select value={statusFilter} onValueChange={setStatusFilter}>
            <SelectTrigger className="w-40">
              <SelectValue placeholder="Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="">All Status</SelectItem>
              <SelectItem value="DRAFT">Draft</SelectItem>
              <SelectItem value="SIGNED">Signed</SelectItem>
              <SelectItem value="VERIFIED">Verified</SelectItem>
              <SelectItem value="PENDING">Pending</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Report ID</TableHead>
              <TableHead>Patient</TableHead>
              <TableHead>Study UID</TableHead>
              <TableHead>Report Type</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Created</TableHead>
              <TableHead>Verified</TableHead>
              <TableHead>Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {filteredReports.map((report) => (
              <TableRow key={report.id}>
                <TableCell className="font-medium">{report.report_id}</TableCell>
                <TableCell>
                  <div>
                    <div className="font-medium">{report.patient_name}</div>
                    <div className="text-sm text-gray-500">ID: {report.patient_id}</div>
                  </div>
                </TableCell>
                <TableCell className="font-mono text-xs">
                  {report.study_instance_uid?.substring(0, 20)}...
                </TableCell>
                <TableCell>
                  <Badge variant="outline">{report.report_type}</Badge>
                </TableCell>
                <TableCell>{getStatusBadge(report.report_status)}</TableCell>
                <TableCell>
                  {new Date(report.created_at).toLocaleDateString()}
                </TableCell>
                <TableCell>
                  {report.verified_at ? new Date(report.verified_at).toLocaleDateString() : '-'}
                </TableCell>
                <TableCell>
                  <div className="flex gap-2">
                    <Button variant="outline" size="sm">
                      <FileText className="w-4 h-4 mr-1" /> View
                    </Button>
                    {report.report_status === 'DRAFT' && (
                      <Button size="sm" onClick={() => handleSignReport(report.id)}>
                        Sign
                      </Button>
                    )}
                    {report.report_status === 'SIGNED' && (
                      <Button size="sm" onClick={() => handleVerifyReport(report.id)}>
                        <CheckCircle className="w-4 h-4 mr-1" /> Verify
                      </Button>
                    )}
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
        
        {filteredReports.length === 0 && (
          <div className="text-center py-8 text-gray-500">
            No reports found matching your filters.
          </div>
        )}
      </CardContent>
    </Card>
  );
};

export default RadiologyReports;