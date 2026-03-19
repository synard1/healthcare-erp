'use client';

import React, { useState, useMemo, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Checkbox } from '@/components/ui/checkbox';
import { ScrollArea } from '@/components/ui/scroll-area';
import { AlertDialog, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog';
import { toast } from 'sonner';
import { Search, ArrowRight, ArrowLeft } from 'lucide-react';
import { permissionsApi, PermissionResponse } from '@/api/users';

interface PermissionMatrixProps {
  roleId?: string;
  initialPermissions: string[];
  onPermissionsChange: (permissionIds: string[]) => void;
}

export const PermissionMatrix: React.FC<PermissionMatrixProps> = ({
  roleId,
  initialPermissions,
  onPermissionsChange,
}) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [assignedIds, setAssignedIds] = useState<Set<string>>(new Set(initialPermissions));
  const [showWildcardPrompt, setShowWildcardPrompt] = useState(false);
  const [pendingModule, setPendingModule] = useState<string | null>(null);

  const { data: allPermissions = [], isLoading } = useQuery({
    queryKey: ['permissions'],
    queryFn: () => permissionsApi.list(),
  });

  // Group permissions by module
  const groupedPermissions = useMemo(() => {
    const filtered = allPermissions.filter(p =>
      p.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      p.description?.toLowerCase().includes(searchQuery.toLowerCase())
    );
    const groups: Record<string, PermissionResponse[]> = {};
    filtered.forEach(p => {
      if (!groups[p.module]) groups[p.module] = [];
      groups[p.module].push(p);
    });
    return groups;
  }, [allPermissions, searchQuery]);

  const availablePermissions = useMemo(() => {
    return allPermissions.filter(p => !assignedIds.has(p.id));
  }, [allPermissions, assignedIds]);

  const assignedPermissions = useMemo(() => {
    return allPermissions.filter(p => assignedIds.has(p.id));
  }, [allPermissions, assignedIds]);

  // Format permission name to readable "can [action] [resource]"
  const formatPermissionStatement = (permission: PermissionResponse): string => {
    // Extract action and resource from permission name (e.g., "patients:read" -> "can read patients")
    const [resource, action] = permission.name.split(':');
    if (action) {
      return `can ${action} ${resource}`;
    }
    return permission.name;
  };

  const handleToggle = (permissionId: string, module: string) => {
    const currentModulePermissions = assignedPermissions.filter(p => p.module === module);
    const allInModule = groupedPermissions[module] || [];
    const isCurrentlyAssigned = assignedIds.has(permissionId);

    let newAssigned = new Set(assignedIds);

    if (isCurrentlyAssigned) {
      newAssigned.delete(permissionId);
    } else {
      // Check if this completes the module wildcard
      if (currentModulePermissions.length + 1 === allInModule.length) {
        // All permissions for this module would be assigned
        setPendingModule(module);
        setShowWildcardPrompt(true);
        return;
      }
      newAssigned.add(permissionId);
    }

    setAssignedIds(newAssigned);
  };

  const confirmWildcard = () => {
    if (pendingModule) {
      const allForModule = groupedPermissions[pendingModule] || [];
      const newAssigned = new Set(assignedIds);
      allForModule.forEach(p => newAssigned.add(p.id));
      setAssignedIds(newAssigned);
      toast.success(`Granted all ${pendingModule} permissions (${allForModule.length})`);
    }
    setShowWildcardPrompt(false);
    setPendingModule(null);
  };

  const cancelWildcard = () => {
    setShowWildcardPrompt(false);
    setPendingModule(null);
  };

  const moveAll = (direction: 'left' | 'right') => {
    if (direction === 'right') {
      // Move all available to assigned
      const allIds = new Set(assignedIds);
      availablePermissions.forEach(p => allIds.add(p.id));
      setAssignedIds(allIds);
    } else {
      // Move all assigned to available (clear)
      setAssignedIds(new Set());
    }
  };

  const moveSingle = (permissionId: string, direction: 'left' | 'right') => {
    setAssignedIds(prev => {
      const next = new Set(prev);
      if (direction === 'right') {
        next.add(permissionId);
      } else {
        next.delete(permissionId);
      }
      return next;
    });
  };

  // Notify parent of changes
  useEffect(() => {
    onPermissionsChange(Array.from(assignedIds));
  }, [assignedIds, onPermissionsChange]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-8">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Search */}
      <div className="flex items-center gap-4">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search permissions..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-9"
          />
        </div>
        <Button variant="outline" size="sm" onClick={() => setSearchQuery('')}>
          Clear
        </Button>
      </div>

      <div className="flex gap-4">
        {/* Available Panel */}
        <div className="flex-1 space-y-2">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-medium">Available Permissions ({availablePermissions.length})</h4>
            <Button variant="ghost" size="sm" onClick={() => moveAll('right')} disabled={availablePermissions.length === 0}>
              Add All →
            </Button>
          </div>
          <ScrollArea className="h-[400px] border rounded-md p-2">
            <div className="space-y-1">
              {Object.entries(groupedPermissions).map(([module, perms]) => {
                const availableInModule = perms.filter(p => !assignedIds.has(p.id));
                if (availableInModule.length === 0) return null;
                return (
                  <div key={module} className="mb-4">
                    <div className="text-xs font-semibold text-muted-foreground uppercase mb-1">{module}</div>
                    {availableInModule.map(permission => (
                      <div
                        key={permission.id}
                        className="flex items-center gap-2 p-2 hover:bg-muted rounded cursor-pointer"
                        onClick={() => moveSingle(permission.id, 'right')}
                      >
                        <Checkbox checked={false} />
                        <div className="flex-1 text-sm">
                          <div>{permission.name}</div>
                          {permission.description && (
                            <div className="text-xs text-muted-foreground">{permission.description}</div>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                );
              })}
            </div>
          </ScrollArea>
        </div>

        {/* Transfer buttons */}
        <div className="flex flex-col items-center justify-center gap-2">
          <Button
            size="icon"
            variant="ghost"
            onClick={() => moveAll('right')}
            disabled={availablePermissions.length === 0}
          >
            <ArrowRight className="h-4 w-4" />
          </Button>
          <Button
            size="icon"
            variant="ghost"
            onClick={() => moveAll('left')}
            disabled={assignedPermissions.length === 0}
          >
            <ArrowLeft className="h-4 w-4" />
          </Button>
        </div>

        {/* Assigned Panel */}
        <div className="flex-1 space-y-2">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-medium">Assigned Permissions ({assignedPermissions.length})</h4>
            <div className="text-sm text-muted-foreground">
              {assignedPermissions.length} selected
            </div>
          </div>
          <ScrollArea className="h-[400px] border rounded-md p-2">
            <div className="space-y-1">
              {Object.entries(groupedPermissions).map(([module, perms]) => {
                const assignedInModule = perms.filter(p => assignedIds.has(p.id));
                if (assignedInModule.length === 0) return null;
                return (
                  <div key={module} className="mb-4">
                    <div className="text-xs font-semibold text-muted-foreground uppercase mb-1">{module}</div>
                    {assignedInModule.map(permission => (
                      <div
                        key={permission.id}
                        className="flex items-center gap-2 p-2 hover:bg-muted rounded cursor-pointer"
                        onClick={() => moveSingle(permission.id, 'left')}
                      >
                        <Checkbox checked={true} />
                        <div className="flex-1 text-sm">
                          <div>{permission.name}</div>
                          {permission.description && (
                            <div className="text-xs text-muted-foreground">{permission.description}</div>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                );
              })}
            </div>
          </ScrollArea>
        </div>
      </div>

      {/* Live Preview Panel */}
      <div className="border rounded-md p-4 bg-muted/30">
        <div className="flex items-center justify-between mb-3">
          <h4 className="text-sm font-medium">Permission Preview</h4>
          <span className="text-sm text-muted-foreground">
            {assignedPermissions.length} permission{assignedPermissions.length !== 1 ? 's' : ''} assigned
          </span>
        </div>
        {assignedPermissions.length === 0 ? (
          <div className="text-sm text-muted-foreground italic">
            No permissions assigned
          </div>
        ) : (
          <ul className="space-y-1">
            {assignedPermissions.map(permission => (
              <li key={permission.id} className="text-sm flex items-center gap-2">
                <span className="text-green-600">✓</span>
                <span>{formatPermissionStatement(permission)}</span>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Wildcard Prompt Dialog */}
      <AlertDialog open={showWildcardPrompt} onOpenChange={setShowWildcardPrompt}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Grant All Permissions for {pendingModule}?</AlertDialogTitle>
            <AlertDialogDescription>
              You've selected all individual permissions for the {pendingModule} module. Would you like to collapse this to a wildcard permission (<code>{pendingModule}:*</code>)? This is equivalent but more maintainable.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <Button variant="outline" onClick={cancelWildcard}>Keep Individual</Button>
            <Button onClick={confirmWildcard}>Use Wildcard</Button>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
};

export default PermissionMatrix;
