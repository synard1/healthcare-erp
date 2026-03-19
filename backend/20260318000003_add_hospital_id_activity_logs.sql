-- Add hospital_id column to activity_logs table
ALTER TABLE activity_logs 
ADD COLUMN IF NOT EXISTS hospital_id UUID REFERENCES hospitals(id) ON DELETE SET NULL;
