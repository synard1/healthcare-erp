import { useEffect } from 'react';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useCreateAttendance, useUpdateAttendance } from '@/lib/api/attendance';
import { useStaff } from '@/lib/api/staff';
import type { AttendanceCreate, AttendanceUpdate, Attendance } from '@/lib/types/attendance';
import { useAuth } from '@/auth/context/auth-context';

const ATTENDANCE_STATUSES = [
  { value: 'present', label: 'Hadir' },
  { value: 'absent', label: 'Absen' },
  { value: 'late', label: 'Terlambat' },
  { value: 'leave', label: 'Cuti' },
  { value: 'sick', label: 'Sakit' },
];

const attendanceSchema = z.object({
  staff_id: z.string().uuid('UUID tidak valid'),
  date: z.string().min(1, 'Tanggal wajib diisi'),
  check_in: z.string().optional().or(z.literal('')),
  check_out: z.string().optional().or(z.literal('')),
  status: z.string().min(1, 'Status wajib dipilih'),
  notes: z.string().optional().or(z.literal('')),
});

type AttendanceFormData = z.infer<typeof attendanceSchema>;

interface AttendanceDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  mode: 'create' | 'edit';
  attendance?: Attendance | null;
  defaultDate?: string;
}

export function AttendanceDialog({ open, onOpenChange, mode, attendance, defaultDate }: AttendanceDialogProps) {
  const createMutation = useCreateAttendance();
  const updateMutation = useUpdateAttendance();
  const { user } = useAuth();

  // Fetch staff for current hospital
  const { data: staffList } = useStaff({ hospital_id: user?.hospital_id || undefined, is_active: true });

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
    setValue,
    watch,
  } = useForm<AttendanceFormData>({
    resolver: zodResolver(attendanceSchema),
    defaultValues: {
      staff_id: attendance?.staff_id || '',
      date: attendance?.date?.slice(0, 10) || defaultDate || '',
      check_in: attendance?.check_in || '',
      check_out: attendance?.check_out || '',
      status: attendance?.status || 'present',
      notes: attendance?.notes || '',
    },
  });

  useEffect(() => {
    if (open) {
      if (attendance) {
        setValue('staff_id', attendance.staff_id);
        setValue('date', attendance.date?.slice(0, 10) || '');
        setValue('check_in', attendance.check_in || '');
        setValue('check_out', attendance.check_out || '');
        setValue('status', attendance.status);
        setValue('notes', attendance.notes || '');
      } else if (defaultDate) {
        setValue('date', defaultDate);
      }
    }
  }, [open, attendance, defaultDate, setValue]);

  const onSubmit = async (data: AttendanceFormData) => {
    try {
      if (mode === 'create') {
        await createMutation.mutateAsync(data);
      } else if (attendance) {
        await updateMutation.mutateAsync({ id: attendance.id, data });
      }
      onOpenChange(false);
      reset();
    } catch (error) {
      console.error('Error submitting attendance:', error);
    }
  };

  const handleOpenChange = (open: boolean) => {
    onOpenChange(open);
    if (!open) {
      reset();
    }
  };

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>
            {mode === 'create' ? 'Tambah Absensi' : 'Edit Absensi'}
          </DialogTitle>
          <DialogDescription>
            {mode === 'create'
              ? 'Catat kehadiran pegawai'
              : 'Edit catatan kehadiran'
            }
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="grid gap-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-4">
              <h3 className="font-medium">Informasi Pegawai & Tanggal</h3>

              <div>
                <Label htmlFor="staff_id">Pegawai *</Label>
                <Select
                  value={watch('staff_id')}
                  onValueChange={(value) => setValue('staff_id', value)}
                  disabled={mode === 'edit'} // Can't change staff in edit mode
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Pilih pegawai" />
                  </SelectTrigger>
                  <SelectContent>
                    {staffList?.map((staff) => (
                      <SelectItem key={staff.id} value={staff.id}>
                        {staff.full_name} {staff.nip ? `(${staff.nip})` : ''}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                {errors.staff_id && (
                  <p className="text-sm text-red-500 mt-1">{errors.staff_id.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="date">Tanggal *</Label>
                <Input
                  id="date"
                  type="date"
                  {...register('date')}
                />
                {errors.date && (
                  <p className="text-sm text-red-500 mt-1">{errors.date.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="status">Status Kehadiran *</Label>
                <Select
                  value={watch('status')}
                  onValueChange={(value) => setValue('status', value)}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Pilih status" />
                  </SelectTrigger>
                  <SelectContent>
                    {ATTENDANCE_STATUSES.map((s) => (
                      <SelectItem key={s.value} value={s.value}>
                        {s.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                {errors.status && (
                  <p className="text-sm text-red-500 mt-1">{errors.status.message}</p>
                )}
              </div>
            </div>

            <div className="space-y-4">
              <h3 className="font-medium">Waktu & Catatan</h3>

              <div>
                <Label htmlFor="check_in">Jam Masuk</Label>
                <Input
                  id="check_in"
                  type="time"
                  {...register('check_in')}
                />
              </div>

              <div>
                <Label htmlFor="check_out">Jam Keluar</Label>
                <Input
                  id="check_out"
                  type="time"
                  {...register('check_out')}
                />
              </div>

              <div>
                <Label htmlFor="notes">Catatan</Label>
                <Textarea
                  id="notes"
                  {...register('notes')}
                  placeholder="Alasan keterlambatan, cuti, sakit, dll"
                  rows={3}
                />
              </div>
            </div>
          </div>

          <div className="flex justify-end gap-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
            >
              Batal
            </Button>
            <Button type="submit" disabled={createMutation.isPending || updateMutation.isPending}>
              {mode === 'create' ? 'Simpan' : 'Update'}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
