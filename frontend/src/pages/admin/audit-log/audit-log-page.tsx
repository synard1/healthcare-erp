'use client';

import React, { useState, useEffect, useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { toast } from 'sonner';
import {
  Search, Filter, Download, Loader2, RefreshCw, ArrowUpDown,
  ChevronDown, ChevronUp, Calendar, User, Activity, Globe,
  FileJson, Clock, AlertTriangle, CheckCircle, XCircle,
  BarChart3, Eye, Copy, Mail, MapPin, Timer, Archive,
  Settings, Fullscreen, Keyboard
} from 'lucide-react';
import { format, subDays, startOfDay, endOfDay, isWithinInterval, formatDistanceToNow } from 'date-fns';

import { usersApi, ActivityLogResponse } from '@/api/users';
import { PermissionGuard } from '@/components/auth/PermissionGuard';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Separator } from '@/components/ui/separator';
import { cn } from '@/lib/utils';
import { LineChart } from '@/components/charts/line-chart';

// Action configuration with metadata
const ACTION_META: Record<string, { label: string; category: 'auth' | 'user' | 'order' | 'license' | 'system'; severity: 'low' | 'medium' | 'high' | 'critical' }> = {
  'auth.login.success': { label: 'Login Success', category: 'auth', severity: 'low' },
  'auth.login.failure': { label: 'Login Failed', category: 'auth', severity: 'medium' },
  'user.login': { label: 'User Login', category: 'user', severity: 'low' },
  'user.logout': { label: 'User Logout', category: 'user', severity: 'low' },
  'user.created': { label: 'User Created', category: 'user', severity: 'low' },
  'user.updated': { label: 'User Updated', category: 'user', severity: 'low' },
  'user.password_reset': { label: 'Password Reset', category: 'user', severity: 'medium' },
  'user.deleted': { label: 'User Deleted', category: 'user', severity: 'high' },
  'order.created': { label: 'Order Created', category: 'order', severity: 'low' },
  'order.updated': { label: 'Order Updated', category: 'order', severity: 'low' },
  'order.approved': { label: 'Order Approved', category: 'order', severity: 'low' },
  'order.rejected': { label: 'Order Rejected', category: 'order', severity: 'medium' },
  'license.created': { label: 'License Created', category: 'license', severity: 'low' },
  'license.updated': { label: 'License Updated', category: 'license', severity: 'low' },
  'license.revoked': { label: 'License Revoked', category: 'license', severity: 'high' },
  'license.expired': { label: 'License Expired', category: 'license', severity: 'medium' },
};

export const AuditLogPage = () => {
  // State
  const [page, setPage] = useState(0);
  const [pageSize, setPageSize] = useState(25);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedAction, setSelectedAction] = useState<string>('all');
  const [categoryFilter, setCategoryFilter] = useState<string>('all');
  const [severityFilter, setSeverityFilter] = useState<string>('all');
  const [dateRange, setDateRange] = useState<{ from: Date; to: Date }>({
    from: subDays(startOfDay(new Date()), 7),
    to: endOfDay(new Date()),
  });
  const [selectedHospital, setSelectedHospital] = useState<string>('all');
  const [expandedRows, setExpandedRows] = useState<Set<string>>(new Set());
  const [selectedLog, setSelectedLog] = useState<ActivityLogResponse | null>(null);
  const [detailModalOpen, setDetailModalOpen] = useState(false);
  const [sortField, setSortField] = useState<keyof ActivityLogResponse>('created_at');
  const [sortDirection, setSortDirection] = useState<'asc' | 'desc'>('desc');

  // Fetch logs from API
  const { data: logs = [], isLoading, error, refetch, isFetching } = useQuery({
    queryKey: ['admin', 'activity-logs', page, pageSize, searchQuery, selectedAction, categoryFilter, severityFilter, dateRange, selectedHospital, sortField, sortDirection],
    queryFn: async () => {
      const params: any = {
        skip: page * pageSize,
        limit: pageSize,
      };

      if (searchQuery.trim()) {
        params.action = searchQuery;
      }

      if (selectedAction && selectedAction !== 'all') {
        params.action = selectedAction;
      }

      if (categoryFilter && categoryFilter !== 'all') {
        if (categoryFilter === 'auth') params.action = '%auth.login%';
      }

      if (selectedHospital && selectedHospital !== 'all') {
        params.tenant_id = selectedHospital;
      }

      if (dateRange.from && dateRange.to) {
        params.created_at_after = format(dateRange.from, "yyyy-MM-dd'T'HH:mm:ss");
        params.created_at_before = format(dateRange.to, "yyyy-MM-dd'T'HH:mm:ss");
      }

      try {
        const response = await usersApi.getAdminActivityLogs(params);
        return response as ActivityLogResponse[];
      } catch (error: any) {
        if (error.response?.status === 403) {
          toast.error('Access denied: Requires admin audit permissions');
        }
        throw error;
      }
    },
    staleTime: 15000,
    keepPreviousData: true,
  });

  // Statistics - recalculated whenever logs change
  const stats = useMemo(() => {
    if (!logs || logs.length === 0) {
      return {
        total: 0,
        authSuccess: 0,
        authFailure: 0,
        uniqueUsers: 0,
        uniqueIPs: 0,
        recentActivity: 0,
      };
    }

    const now = new Date();
    const oneDayAgo = subDays(now, 1);

    return {
      total: logs.length,
      authSuccess: logs.filter(l => l.action === 'auth.login.success').length,
      authFailure: logs.filter(l => l.action === 'auth.login.failure').length,
      uniqueUsers: new Set(logs.map(l => l.user_id)).size,
      uniqueIPs: new Set(logs.filter(l => l.ip_address).map(l => l.ip_address)).size,
      recentActivity: logs.filter(l => {
        const created = new Date(l.created_at);
        return created >= oneDayAgo;
      }).length,
    };
  }, [logs]);

  // Handlers
  const handleSort = (field: keyof ActivityLogResponse) => {
    if (sortField === field) {
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortDirection('desc');
    }
  };

  const toggleRowExpand = (logId: string) => {
    const newExpanded = new Set(expandedRows);
    if (newExpanded.has(logId)) {
      newExpanded.delete(logId);
    } else {
      newExpanded.add(logId);
    }
    setExpandedRows(newExpanded);
  };

  const openDetailModal = (log: ActivityLogResponse) => {
    setSelectedLog(log);
    setDetailModalOpen(true);
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    toast.success('Copied to clipboard');
  };

  const handleExport = (format: 'csv' | 'json') => {
    if (!logs.length) {
      toast.warning('No data to export');
      return;
    }

    let content: string;
    let mimeType: string;

    if (format === 'json') {
      content = JSON.stringify(logs, null, 2);
      mimeType = 'application/json';
    } else {
      // CSV
      const headers = ['ID', 'Action', 'User ID', 'User Name', 'IP Address', 'Created At', 'Details'];
      const rows = logs.map(log => [
        log.id,
        log.action,
        log.user_id,
        log.user_name || '',
        log.ip_address || '',
        log.created_at,
        typeof log.details === 'string' ? log.details : JSON.stringify(log.details)
      ]);
      content = [headers, ...rows].map(row => row.map(cell => `"${cell}"`).join(',')).join('\n');
      mimeType = 'text/csv';
    }

    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `audit-logs-${format(new Date(), 'yyyy-MM-dd-HHmmss')}.${format === 'csv' ? 'csv' : 'json'}`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    toast.success(`Exported ${logs.length} logs as ${format.toUpperCase()}`);
  };

  const handleRefresh = () => {
    refetch();
    toast.success('Logs refreshed');
  };

  // Reset filters
  const resetFilters = () => {
    setSearchQuery('');
    setSelectedAction('all');
    setCategoryFilter('all');
    setSeverityFilter('all');
    setDateRange({
      from: subDays(startOfDay(new Date()), 7),
      to: endOfDay(new Date()),
    });
    setSelectedHospital('all');
    setPage(0);
  };

  // Actions for quick filter
  const quickFilters = [
    { label: 'Last 24h', days: 1 },
    { label: 'Last 7 days', days: 7 },
    { label: 'Last 30 days', days: 30 },
  ];

  const applyQuickFilter = (days: number) => {
    setDateRange({
      from: startOfDay(subDays(new Date(), days)),
      to: endOfDay(new Date()),
    });
    setPage(0);
  };

  // Helper to render details cell
  const renderDetails = (log: ActivityLogResponse) => {
    if (log.action?.startsWith('auth.login')) {
      const details = typeof log.details === 'object' ? log.details : {};
      const parts: string[] = [];

      if (details.email) {
        parts.push(<span key="email" className="flex items-center gap-1"><Mail className="h-3 w-3" />{details.email}</span>);
      }
      if (log.action === 'auth.login.failure' && details.failure_reason) {
        parts.push(<span key="reason" className="flex items-center gap-1 text-red-500"><AlertTriangle className="h-3 w-3" />{details.failure_reason}</span>);
      }

      return parts.length > 0 ? parts : '-';
    }

    // For other events, show JSON or string
    if (typeof log.details === 'string') {
      try {
        const obj = JSON.parse(log.details);
        return <pre className="text-xs bg-muted p-2 rounded overflow-x-auto">{JSON.stringify(obj, null, 2)}</pre>;
      } catch {
        return <span className="truncate">{log.details}</span>;
      }
    }

    return <pre className="text-xs bg-muted p-2 rounded overflow-x-auto">{JSON.stringify(log.details, null, 2)}</pre>;
  };

  // Sort logs client-side
  const sortedLogs = useMemo(() => {
    const sorted = [...logs].sort((a, b) => {
      let aVal: any = a[sortField];
      let bVal: any = b[sortField];

      if (sortField === 'created_at') {
        aVal = new Date(aVal).getTime();
        bVal = new Date(bVal).getTime();
      }

      if (aVal < bVal) return sortDirection === 'asc' ? -1 : 1;
      if (aVal > bVal) return sortDirection === 'asc' ? 1 : -1;
      return 0;
    });
    return sorted;
  }, [logs, sortField, sortDirection]);

  return (
    <PermissionGuard permission={['admin:audit:read', 'users:users:read']} requireAll={false}>
      <div className="space-y-6 p-6 bg-background min-h-screen">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold tracking-tight bg-gradient-to-r from-primary to-primary/60 bg-clip-text text-transparent">
              Audit Logs
            </h1>
            <p className="text-muted-foreground mt-1">
              System activity monitoring and forensic trail analysis
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="outline" onClick={handleRefresh} disabled={isFetching}>
              <RefreshCw className={`mr-2 h-4 w-4 ${isFetching ? 'animate-spin' : ''}`} />
              Refresh
            </Button>
            <Button variant="outline" onClick={() => handleExport('csv')} disabled={!logs.length}>
              <Download className="mr-2 h-4 w-4" />
              Export CSV
            </Button>
          </div>
        </div>

        {/* Statistics Cards */}
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-5">
          <Card className="bg-gradient-to-br from-blue-50 to-blue-100/50 dark:from-blue-950/20 dark:to-blue-900/20 border-blue-200 dark:border-blue-800">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Total Events</CardTitle>
              <Activity className="h-4 w-4 text-blue-600 dark:text-blue-400" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stats.total.toLocaleString()}</div>
              <p className="text-xs text-muted-foreground">
                {isFetching ? 'Updating...' : 'All-time records'}
              </p>
            </CardContent>
          </Card>

          <Card className="bg-gradient-to-br from-green-50 to-green-100/50 dark:from-green-950/20 dark:to-green-900/20 border-green-200 dark:border-green-800">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Successful Logins</CardTitle>
              <CheckCircle className="h-4 w-4 text-green-600 dark:text-green-400" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stats.authSuccess.toLocaleString()}</div>
              <p className="text-xs text-muted-foreground">
                {stats.total > 0 ? `${((stats.authSuccess / stats.total) * 100).toFixed(1)}%` : '-'}
              </p>
            </CardContent>
          </Card>

          <Card className="bg-gradient-to-br from-red-50 to-red-100/50 dark:from-red-950/20 dark:to-red-900/20 border-red-200 dark:border-red-800">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Failed Logins</CardTitle>
              <XCircle className="h-4 w-4 text-red-600 dark:text-red-400" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stats.authFailure.toLocaleString()}</div>
              <p className="text-xs text-muted-foreground">
                {stats.total > 0 ? `${((stats.authFailure / stats.total) * 100).toFixed(1)}%` : '-'}
              </p>
            </CardContent>
          </Card>

          <Card className="bg-gradient-to-br from-purple-50 to-purple-100/50 dark:from-purple-950/20 dark:to-purple-900/20 border-purple-200 dark:border-purple-800">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Unique Users</CardTitle>
              <User className="h-4 w-4 text-purple-600 dark:text-purple-400" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stats.uniqueUsers.toLocaleString()}</div>
              <p className="text-xs text-muted-foreground">Distinct accounts</p>
            </CardContent>
          </Card>

          <Card className="bg-gradient-to-br from-amber-50 to-amber-100/50 dark:from-amber-950/20 dark:to-amber-900/20 border-amber-200 dark:border-amber-800">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Recent Activity</CardTitle>
              <Clock className="h-4 w-4 text-amber-600 dark:text-amber-400" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stats.recentActivity.toLocaleString()}</div>
              <p className="text-xs text-muted-foreground">Last 24 hours</p>
            </CardContent>
          </Card>
        </div>

        {/* Filters */}
        <Card className="border-2">
          <CardHeader className="pb-4">
            <CardTitle className="text-lg flex items-center gap-2">
              <Filter className="h-5 w-5" />
              Filters & Search
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Row 1: Search & Action */}
            <div className="flex flex-col md:flex-row gap-4">
              <div className="flex-1 relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search by action, user, IP, or details..."
                  value={searchQuery}
                  onChange={(e) => { setSearchQuery(e.target.value); setPage(0); }}
                  className="pl-9"
                />
              </div>
              <Select value={selectedAction} onValueChange={(val) => { setSelectedAction(val); setPage(0); }}>
                <SelectTrigger className="w-[220px]">
                  <SelectValue placeholder="Action type" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Actions</SelectItem>
                  {Object.entries(ACTION_META).map(([value, meta]) => (
                    <SelectItem key={value} value={value}>{meta.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Select value={categoryFilter} onValueChange={(val) => { setCategoryFilter(val); setPage(0); }}>
                <SelectTrigger className="w-[150px]">
                  <SelectValue placeholder="Category" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Categories</SelectItem>
                  <SelectItem value="auth">Authentication</SelectItem>
                  <SelectItem value="user">User Mgmt</SelectItem>
                  <SelectItem value="order">Orders</SelectItem>
                  <SelectItem value="license">Licenses</SelectItem>
                  <SelectItem value="system">System</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Row 2: Date range & Hospital */}
            <div className="flex flex-col md:flex-row gap-4">
              <div className="flex items-center gap-2">
                <Calendar className="h-4 w-4 text-muted-foreground" />
                <div className="flex items-center gap-2">
                  <Input
                    type="date"
                    value={format(dateRange.from, 'yyyy-MM-dd')}
                    onChange={(e) => setDateRange(prev => ({ ...prev, from: startOfDay(new Date(e.target.value)) }))}
                    className="w-auto"
                  />
                  <span>to</span>
                  <Input
                    type="date"
                    value={format(dateRange.to, 'yyyy-MM-dd')}
                    onChange={(e) => setDateRange(prev => ({ ...prev, to: endOfDay(new Date(e.target.value)) }))}
                    className="w-auto"
                  />
                </div>
              </div>
              <div className="flex gap-2 flex-wrap">
                {quickFilters.map(filter => (
                  <Button
                    key={filter.days}
                    variant="outline"
                    size="sm"
                    onClick={() => applyQuickFilter(filter.days)}
                  >
                    {filter.label}
                  </Button>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Activity Chart */}
        {logs.length > 0 && (
          <Card>
            <CardHeader>
              <CardTitle className="text-lg flex items-center gap-2">
                <BarChart3 className="h-5 w-5" />
                Activity Trend (Last {pageSize} entries)
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="h-64">
                <LineChart
                  data={logs.slice(0, 20).reverse().map(log => ({
                    date: format(new Date(log.created_at), 'HH:mm'),
                    value: 1,
                    action: log.action,
                  }))}
                  xKey="date"
                  yKey="value"
                  color="hsl(var(--primary))"
                />
              </div>
            </CardContent>
          </Card>
        )}

        {/* Main Table */}
        <Card className="overflow-hidden border-2">
          <CardHeader className="bg-muted/30">
            <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
              <div>
                <CardTitle>Activity Events</CardTitle>
                <CardDescription>
                  {logs.length} events | Page {page + 1}
                </CardDescription>
              </div>
              <div className="flex items-center gap-2">
                <Select value={pageSize.toString()} onValueChange={(val) => { setPageSize(Number(val)); setPage(0); }}>
                  <SelectTrigger className="w-[80px]">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="10">10</SelectItem>
                    <SelectItem value="25">25</SelectItem>
                    <SelectItem value="50">50</SelectItem>
                    <SelectItem value="100">100</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
          </CardHeader>

          <CardContent className="p-0">
            {isLoading ? (
              <div className="flex items-center justify-center py-16">
                <div className="flex flex-col items-center gap-4">
                  <Loader2 className="h-12 w-12 animate-spin text-primary" />
                  <p className="text-muted-foreground">Loading audit logs...</p>
                </div>
              </div>
            ) : (
              <>
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader className="bg-muted/30">
                      <TableRow>
                        <TableHead
                          className="cursor-pointer hover:bg-muted/50"
                          onClick={() => handleSort('created_at')}
                        >
                          <div className="flex items-center gap-1">
                            Timestamp
                            {sortField === 'created_at' && (
                              sortDirection === 'asc' ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />
                            )}
                          </div>
                        </TableHead>
                        <TableHead
                          className="cursor-pointer hover:bg-muted/50"
                          onClick={() => handleSort('user_name')}
                        >
                          <div className="flex items-center gap-1">
                            User
                            {sortField === 'user_name' && (
                              sortDirection === 'asc' ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />
                            )}
                          </div>
                        </TableHead>
                        <TableHead
                          className="cursor-pointer hover:bg-muted/50"
                          onClick={() => handleSort('action')}
                        >
                          <div className="flex items-center gap-1">
                            Action
                            {sortField === 'action' && (
                              sortDirection === 'asc' ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />
                            )}
                          </div>
                        </TableHead>
                        <TableHead>Details</TableHead>
                        <TableHead>IP Address</TableHead>
                        <TableHead className="text-right">Actions</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {sortedLogs.length === 0 ? (
                        <TableRow>
                          <TableCell colSpan={6} className="text-center py-16 text-muted-foreground">
                            <div className="flex flex-col items-center gap-2">
                              <Activity className="h-12 w-12 opacity-20" />
                              <p className="text-lg font-medium">No activity logs found</p>
                              <p className="text-sm">Try adjusting your filters or date range</p>
                            </div>
                          </TableCell>
                        </TableRow>
                      ) : (
                        sortedLogs.map((log) => {
                          const meta = ACTION_META[log.action] || { label: log.action, category: 'system', severity: 'low' };
                          const isExpanded = expandedRows.has(log.id);
                          const timeAgo = formatDistanceToNow(new Date(log.created_at), { addSuffix: true });

                          return (
                            <React.Fragment key={log.id}>
                              <TableRow
                                className={cn(
                                  "group cursor-pointer hover:bg-muted/50 transition-colors",
                                  meta.severity === 'critical' && "bg-red-50/50 dark:bg-red-950/10",
                                  meta.severity === 'high' && "bg-orange-50/50 dark:bg-orange-950/10"
                                )}
                                onClick={() => toggleRowExpand(log.id)}
                              >
                                <TableCell className="whitespace-nowrap">
                                  <div className="flex flex-col">
                                    <span className="text-xs font-medium">{timeAgo}</span>
                                    <span className="text-xs text-muted-foreground">
                                      {format(new Date(log.created_at), 'MMM dd, yyyy HH:mm:ss')}
                                    </span>
                                  </div>
                                </TableCell>
                                <TableCell className="font-medium">
                                  <div className="flex flex-col">
                                    <span>{log.user_name || `User: ${log.user_id?.slice(0, 8)}...`}</span>
                                    {log.action?.startsWith('auth.login') && log.details?.email && (
                                      <span className="text-xs text-muted-foreground flex items-center gap-1">
                                        <Mail className="h-3 w-3" />{log.details.email}
                                      </span>
                                    )}
                                  </div>
                                </TableCell>
                                <TableCell>
                                  <Badge
                                    variant={
                                      meta.severity === 'critical' || meta.severity === 'high' ? 'destructive' :
                                      log.action === 'auth.login.success' ? 'default' :
                                      log.action.includes('created') ? 'outline' : 'secondary'
                                    }
                                    className="font-medium"
                                  >
                                    {meta.label}
                                  </Badge>
                                  <div className="text-xs text-muted-foreground mt-1">
                                    {meta.category.toUpperCase()}
                                  </div>
                                </TableCell>
                                <TableCell className="max-w-md">
                                  <div className="truncate">
                                    {typeof log.details === 'string' ? (
                                      <span className="font-mono text-xs">{JSON.parse(log.details).email || log.details.slice(0, 60)}</span>
                                    ) : (
                                      <span className="font-mono text-xs">{JSON.stringify(log.details).slice(0, 60)}...</span>
                                    )}
                                  </div>
                                </TableCell>
                                <TableCell className="font-mono text-xs">
                                  {log.ip_address || '-'}
                                </TableCell>
                                <TableCell className="text-right">
                                  <div className="flex items-center justify-end gap-1">
                                    <Button
                                      variant="ghost"
                                      size="icon"
                                      className="h-8 w-8"
                                      onClick={(e) => { e.stopPropagation(); openDetailModal(log); }}
                                    >
                                      <Eye className="h-4 w-4" />
                                    </Button>
                                    <Button
                                      variant="ghost"
                                      size="icon"
                                      className="h-8 w-8"
                                      onClick={(e) => { e.stopPropagation(); copyToClipboard(JSON.stringify(log)); }}
                                    >
                                      <Copy className="h-4 w-4" />
                                    </Button>
                                  </div>
                                </TableCell>
                              </TableRow>
                              {isExpanded && (
                                <TableRow>
                                  <TableCell colSpan={6} className="bg-muted/20 p-4">
                                    <div className="space-y-3">
                                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                                        <div>
                                          <Label className="text-xs text-muted-foreground">User ID</Label>
                                          <div className="font-mono text-xs flex items-center gap-2">
                                            {log.user_id}
                                            <Button variant="ghost" size="icon" className="h-6 w-6" onClick={() => copyToClipboard(log.user_id)}>
                                              <Copy className="h-3 w-3" />
                                            </Button>
                                          </div>
                                        </div>
                                        <div>
                                          <Label className="text-xs text-muted-foreground">IP Address</Label>
                                          <div className="font-mono text-xs flex items-center gap-2">
                                            {log.ip_address || 'N/A'}
                                            {log.ip_address && (
                                              <Button variant="ghost" size="icon" className="h-6 w-6" onClick={() => copyToClipboard(log.ip_address)}>
                                                <Copy className="h-3 w-3" />
                                              </Button>
                                            )}
                                          </div>
                                        </div>
                                        <div>
                                          <Label className="text-xs text-muted-foreground">Tenant ID</Label>
                                          <div className="font-mono text-xs">{log.tenant_id || 'N/A (Superadmin)'}</div>
                                        </div>
                                        <div>
                                          <Label className="text-xs text-muted-foreground">Severity</Label>
                                          <Badge variant={meta.severity === 'critical' ? 'destructive' : 'outline'}>
                                            {meta.severity.toUpperCase()}
                                          </Badge>
                                        </div>
                                      </div>
                                      <Separator />
                                      <div>
                                        <Label className="text-xs text-muted-foreground mb-2 block">Full Details (JSON)</Label>
                                        <pre className="bg-muted p-3 rounded-lg overflow-x-auto text-xs font-mono max-h-48 overflow-y-auto">
                                          {JSON.stringify(log.details, null, 2)}
                                        </pre>
                                      </div>
                                    </div>
                                  </TableCell>
                                </TableRow>
                              )}
                            </React.Fragment>
                          );
                        })
                      )}
                  </TableBody>
                </Table>
                </div> {/* CLOSE overflow-x-auto */}

                {/* Pagination */}
                {logs.length >= pageSize && (
                  <div className="flex items-center justify-between p-4 border-t">
                    <div className="text-sm text-muted-foreground">
                      Showing {page * pageSize + 1} to {Math.min((page + 1) * pageSize, logs.length)} of {logs.length} entries
                    </div>
                    <div className="flex items-center gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => setPage(p => Math.max(0, p - 1))}
                        disabled={page === 0 || isLoading}
                      >
                        Previous
                      </Button>
                      <span className="text-sm font-mono">
                        Page {page + 1}
                      </span>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => setPage(p => p + 1)}
                        disabled={logs.length < pageSize || isLoading}
                      >
                        Next
                      </Button>
                    </div>
                  </div>
                )}
              </>
            )}
          </CardContent>
        </Card>

        {/* Detail Modal */}
        <Dialog open={detailModalOpen} onOpenChange={setDetailModalOpen}>
          <DialogContent className="max-w-4xl max-h-[90vh] overflow-hidden flex flex-col">
            <DialogHeader>
              <DialogTitle className="flex items-center gap-2">
                <Activity className="h-5 w-5" />
                Audit Log Details
              </DialogTitle>
              <DialogDescription>
                Complete forensic information for this event
              </DialogDescription>
            </DialogHeader>
            {selectedLog && (
              <div className="grid gap-6 py-4 overflow-y-auto flex-1">
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-1">
                    <Label className="text-xs text-muted-foreground">Event ID</Label>
                    <div className="flex items-center gap-2">
                      <code className="text-xs font-mono bg-muted px-2 py-1 rounded">{selectedLog.id}</code>
                      <Button variant="ghost" size="icon" className="h-6 w-6" onClick={() => copyToClipboard(selectedLog.id)}>
                        <Copy className="h-3 w-3" />
                      </Button>
                    </div>
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs text-muted-foreground">Timestamp</Label>
                    <div className="text-sm font-medium">
                      {format(new Date(selectedLog.created_at), 'PPpp')}
                    </div>
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs text-muted-foreground">Action Type</Label>
                    <Badge variant="outline">{ACTION_META[selectedLog.action]?.label || selectedLog.action}</Badge>
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs text-muted-foreground">Severity</Label>
                    <Badge variant={selectedLog.action.includes('failure') ? 'destructive' : 'default'}>
                      {selectedLog.action.includes('failure') ? 'HIGH' : 'LOW'}
                    </Badge>
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs text-muted-foreground">User</Label>
                    <div className="text-sm">
                      <div>{selectedLog.user_name || 'N/A'}</div>
                      <div className="text-xs text-muted-foreground font-mono">{selectedLog.user_id}</div>
                    </div>
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs text-muted-foreground">IP Address</Label>
                    <div className="flex items-center gap-2">
                      <code className="text-sm font-mono">{selectedLog.ip_address || 'N/A'}</code>
                      {selectedLog.ip_address && (
                        <Button variant="ghost" size="icon" className="h-6 w-6" onClick={() => copyToClipboard(selectedLog.ip_address)}>
                          <Copy className="h-3 w-3" />
                        </Button>
                      )}
                    </div>
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs text-muted-foreground">Tenant</Label>
                    <div className="text-sm font-mono">{selectedLog.tenant_id || 'N/A (Superadmin)'}</div>
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs text-muted-foreground">User Agent</Label>
                    <div className="text-sm truncate" title={JSON.parse(selectedLog.details as string)?.user_agent || 'N/A'}>
                      {JSON.parse(selectedLog.details as string)?.user_agent || 'N/A'}
                    </div>
                  </div>
                </div>
                <Separator />
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <Label className="text-sm font-medium">Complete Details (JSON)</Label>
                    <Button variant="outline" size="sm" onClick={() => copyToClipboard(JSON.stringify(selectedLog, null, 2))}>
                      <Copy className="mr-2 h-3 w-3" /> Copy JSON
                    </Button>
                  </div>
                  <ScrollArea className="h-[400px] w-full rounded-md border bg-muted/30 p-4">
                    <pre className="text-xs font-mono whitespace-pre-wrap">
                      {JSON.stringify(selectedLog, null, 2)}
                    </pre>
                  </ScrollArea>
                </div>
              </div>
            )}
            <DialogFooter>
              <Button variant="outline" onClick={() => setDetailModalOpen(false)}>
                Close
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>
    </PermissionGuard>
  );
};

export default AuditLogPage;
