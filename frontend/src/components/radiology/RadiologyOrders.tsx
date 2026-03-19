import React, { useState, useEffect } from 'react';
import { 
  Table, 
  TableBody, 
  TableCell, 
  TableHead, 
  TableHeader, 
  TableRow 
} from '@/components/ui/table';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Plus, Search, Filter } from 'lucide-react';

interface RadiologyOrder {
  id: string;
  accession_number: string;
  patient_id: string;
  patient_name: string;
  patient_dob?: string;
  patient_sex?: string;
  order_status: string;
  modality?: string;
  scheduled_at?: string;
  priority: string;
  created_at: string;
}

const RadiologyOrders: React.FC = () => {
  const [orders, setOrders] = useState<RadiologyOrder[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [modalityFilter, setModalityFilter] = useState('');

  useEffect(() => {
    fetchOrders();
  }, []);

  const fetchOrders = async () => {
    try {
      setLoading(true);
      // Mock data - replace with actual API call
      const mockOrders: RadiologyOrder[] = [
        {
          id: '1',
          accession_number: 'ACC-20250305-001',
          patient_id: 'P001',
          patient_name: 'John Doe',
          patient_dob: '1980-01-15',
          patient_sex: 'M',
          order_status: 'CREATED',
          modality: 'CT',
          scheduled_at: '2025-03-05T10:00:00Z',
          priority: 'ROUTINE',
          created_at: '2025-03-05T08:30:00Z'
        },
        {
          id: '2',
          accession_number: 'ACC-20250305-002',
          patient_id: 'P002',
          patient_name: 'Jane Smith',
          patient_dob: '1975-08-22',
          patient_sex: 'F',
          order_status: 'SCHEDULED',
          modality: 'MRI',
          scheduled_at: '2025-03-05T14:30:00Z',
          priority: 'URGENT',
          created_at: '2025-03-05T09:15:00Z'
        }
      ];
      setOrders(mockOrders);
    } catch (error) {
      console.error('Error fetching orders:', error);
    } finally {
      setLoading(false);
    }
  };

  const filteredOrders = orders.filter(order => {
    const matchesSearch = order.patient_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         order.accession_number.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         order.patient_id.toLowerCase().includes(searchTerm.toLowerCase());
    
    const matchesStatus = !statusFilter || order.order_status === statusFilter;
    const matchesModality = !modalityFilter || order.modality === modalityFilter;
    
    return matchesSearch && matchesStatus && matchesModality;
  });

  const getStatusBadge = (status: string) => {
    const statusConfig = {
      'CREATED': { variant: 'secondary', label: 'Created' },
      'SCHEDULED': { variant: 'default', label: 'Scheduled' },
      'IN_PROGRESS': { variant: 'warning', label: 'In Progress' },
      'COMPLETED': { variant: 'success', label: 'Completed' },
      'CANCELLED': { variant: 'destructive', label: 'Cancelled' }
    };
    
    const config = statusConfig[status as keyof typeof statusConfig] || { variant: 'secondary', label: status };
    return <Badge variant={config.variant as any}>{config.label}</Badge>;
  };

  const getPriorityBadge = (priority: string) => {
    const priorityConfig = {
      'ROUTINE': { variant: 'secondary', label: 'Routine' },
      'URGENT': { variant: 'destructive', label: 'Urgent' },
      'STAT': { variant: 'destructive', label: 'STAT' }
    };
    
    const config = priorityConfig[priority as keyof typeof priorityConfig] || { variant: 'secondary', label: priority };
    return <Badge variant={config.variant as any}>{config.label}</Badge>;
  };

  if (loading) {
    return (
      <Card>
        <CardContent className="p-6">
          <div className="text-center">Loading orders...</div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex justify-between items-center">
          <div>
            <CardTitle>Radiology Orders</CardTitle>
            <CardDescription>
              Manage and view radiology orders
            </CardDescription>
          </div>
          <Button>
            <Plus className="w-4 h-4 mr-2" />
            New Order
          </Button>
        </div>
      </CardHeader>
      
      <CardContent>
        <div className="flex gap-4 mb-6">
          <div className="flex-1">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500 w-4 h-4" />
              <Input
                placeholder="Search by patient name, ID, or accession number..."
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
              <SelectItem value="CREATED">Created</SelectItem>
              <SelectItem value="SCHEDULED">Scheduled</SelectItem>
              <SelectItem value="IN_PROGRESS">In Progress</SelectItem>
              <SelectItem value="COMPLETED">Completed</SelectItem>
              <SelectItem value="CANCELLED">Cancelled</SelectItem>
            </SelectContent>
          </Select>
          
          <Select value={modalityFilter} onValueChange={setModalityFilter}>
            <SelectTrigger className="w-40">
              <SelectValue placeholder="Modality" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="">All Modalities</SelectItem>
              <SelectItem value="CT">CT</SelectItem>
              <SelectItem value="MRI">MRI</SelectItem>
              <SelectItem value="XRAY">X-Ray</SelectItem>
              <SelectItem value="US">Ultrasound</SelectItem>
            </SelectContent>
          </Select>
          
          <Button variant="outline">
            <Filter className="w-4 h-4 mr-2" />
            Filter
          </Button>
        </div>

        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Accession #</TableHead>
              <TableHead>Patient</TableHead>
              <TableHead>Patient ID</TableHead>
              <TableHead>Modality</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Priority</TableHead>
              <TableHead>Scheduled</TableHead>
              <TableHead>Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {filteredOrders.map((order) => (
              <TableRow key={order.id}>
                <TableCell className="font-medium">{order.accession_number}</TableCell>
                <TableCell>
                  <div>
                    <div className="font-medium">{order.patient_name}</div>
                    <div className="text-sm text-gray-500">
                      {order.patient_dob} • {order.patient_sex}
                    </div>
                  </div>
                </TableCell>
                <TableCell>{order.patient_id}</TableCell>
                <TableCell>
                  <Badge variant="outline">{order.modality}</Badge>
                </TableCell>
                <TableCell>{getStatusBadge(order.order_status)}</TableCell>
                <TableCell>{getPriorityBadge(order.priority)}</TableCell>
                <TableCell>
                  {order.scheduled_at ? new Date(order.scheduled_at).toLocaleString() : 'Not scheduled'}
                </TableCell>
                <TableCell>
                  <div className="flex gap-2">
                    <Button variant="outline" size="sm">View</Button>
                    <Button variant="outline" size="sm">Edit</Button>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
        
        {filteredOrders.length === 0 && (
          <div className="text-center py-8 text-gray-500">
            No orders found matching your filters.
          </div>
        )}
      </CardContent>
    </Card>
  );
};

export default RadiologyOrders;