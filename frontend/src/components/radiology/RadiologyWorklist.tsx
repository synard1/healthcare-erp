import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { RefreshCw, Play, Check, X } from 'lucide-react';

interface WorklistItem {
  id: string;
  accession_number: string;
  patient_id: string;
  patient_name: string;
  modality: string;
  scheduled_at?: string;
  sps_status: string;
  study_instance_uid?: string;
}

const RadiologyWorklist: React.FC = () => {
  const [worklistItems, setWorklistItems] = useState<WorklistItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedModality, setSelectedModality] = useState('CT');
  const [refreshing, setRefreshing] = useState(false);

  const modalities = ['CT', 'MRI', 'XRAY', 'US', 'MG'];

  useEffect(() => {
    fetchWorklist();
  }, [selectedModality]);

  const fetchWorklist = async () => {
    try {
      setLoading(true);
      // Mock data - replace with actual API call
      const mockWorklist: WorklistItem[] = [
        {
          id: '1',
          accession_number: 'ACC-20250305-001',
          patient_id: 'P001',
          patient_name: 'John Doe',
          modality: 'CT',
          scheduled_at: '2025-03-05T10:00:00Z',
          sps_status: 'SCHEDULED',
          study_instance_uid: '1.2.3.4.5.6.7.8.9'
        },
        {
          id: '2',
          accession_number: 'ACC-20250305-002',
          patient_id: 'P002',
          patient_name: 'Jane Smith',
          modality: 'CT',
          scheduled_at: '2025-03-05T11:30:00Z',
          sps_status: 'ARRIVED',
          study_instance_uid: '1.2.3.4.5.6.7.8.10'
        },
        {
          id: '3',
          accession_number: 'ACC-20250305-003',
          patient_id: 'P003',
          patient_name: 'Bob Johnson',
          modality: 'MRI',
          scheduled_at: '2025-03-05T14:00:00Z',
          sps_status: 'STARTED',
          study_instance_uid: '1.2.3.4.5.6.7.8.11'
        }
      ];
      
      // Filter by selected modality
      const filteredItems = mockWorklist.filter(item => item.modality === selectedModality);
      setWorklistItems(filteredItems);
    } catch (error) {
      console.error('Error fetching worklist:', error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const handleRefresh = () => {
    setRefreshing(true);
    fetchWorklist();
  };

  const updateWorklistStatus = async (itemId: string, newStatus: string) => {
    try {
      // Mock API call - replace with actual implementation
      setWorklistItems(prev => 
        prev.map(item => 
          item.id === itemId ? { ...item, sps_status: newStatus } : item
        )
      );
    } catch (error) {
      console.error('Error updating worklist status:', error);
    }
  };

  const getStatusBadge = (status: string) => {
    const statusConfig = {
      'SCHEDULED': { variant: 'secondary', label: 'Scheduled' },
      'ARRIVED': { variant: 'default', label: 'Arrived' },
      'STARTED': { variant: 'warning', label: 'Started' },
      'COMPLETED': { variant: 'success', label: 'Completed' },
      'DISCONTINUED': { variant: 'destructive', label: 'Discontinued' }
    };
    
    const config = statusConfig[status as keyof typeof statusConfig] || { variant: 'secondary', label: status };
    return <Badge variant={config.variant as any}>{config.label}</Badge>;
  };

  const getActionButtons = (item: WorklistItem) => {
    switch (item.sps_status) {
      case 'SCHEDULED':
        return (
          <Button size="sm" onClick={() => updateWorklistStatus(item.id, 'ARRIVED')}>
            Mark Arrived
          </Button>
        );
      case 'ARRIVED':
        return (
          <Button size="sm" onClick={() => updateWorklistStatus(item.id, 'STARTED')}>
            <Play className="w-4 h-4 mr-1" /> Start
          </Button>
        );
      case 'STARTED':
        return (
          <div className="flex gap-2">
            <Button size="sm" onClick={() => updateWorklistStatus(item.id, 'COMPLETED')}>
              <Check className="w-4 h-4 mr-1" /> Complete
            </Button>
            <Button size="sm" variant="outline" onClick={() => updateWorklistStatus(item.id, 'DISCONTINUED')}>
              <X className="w-4 h-4 mr-1" /> Discontinue
            </Button>
          </div>
        );
      default:
        return null;
    }
  };

  if (loading) {
    return (
      <Card>
        <CardContent className="p-6">
          <div className="text-center">Loading worklist...</div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex justify-between items-center">
          <div>
            <CardTitle>DICOM Worklist</CardTitle>
            <CardDescription>
              Manage DICOM modality worklist items
            </CardDescription>
          </div>
          <div className="flex items-center gap-4">
            <Select value={selectedModality} onValueChange={setSelectedModality}>
              <SelectTrigger className="w-32">
                <SelectValue placeholder="Modality" />
              </SelectTrigger>
              <SelectContent>
                {modalities.map(modality => (
                  <SelectItem key={modality} value={modality}>
                    {modality}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            
            <Button variant="outline" onClick={handleRefresh} disabled={refreshing}>
              <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
              Refresh
            </Button>
          </div>
        </div>
      </CardHeader>
      
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Accession #</TableHead>
              <TableHead>Patient</TableHead>
              <TableHead>Modality</TableHead>
              <TableHead>Scheduled Time</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Study UID</TableHead>
              <TableHead>Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {worklistItems.map((item) => (
              <TableRow key={item.id}>
                <TableCell className="font-medium">{item.accession_number}</TableCell>
                <TableCell>
                  <div>
                    <div className="font-medium">{item.patient_name}</div>
                    <div className="text-sm text-gray-500">ID: {item.patient_id}</div>
                  </div>
                </TableCell>
                <TableCell>
                  <Badge variant="outline">{item.modality}</Badge>
                </TableCell>
                <TableCell>
                  {item.scheduled_at ? new Date(item.scheduled_at).toLocaleString() : 'Not scheduled'}
                </TableCell>
                <TableCell>{getStatusBadge(item.sps_status)}</TableCell>
                <TableCell className="font-mono text-xs">
                  {item.study_instance_uid?.substring(0, 20)}...
                </TableCell>
                <TableCell>
                  {getActionButtons(item)}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
        
        {worklistItems.length === 0 && (
          <div className="text-center py-8 text-gray-500">
            No worklist items found for {selectedModality} modality.
          </div>
        )}
      </CardContent>
    </Card>
  );
};

export default RadiologyWorklist;