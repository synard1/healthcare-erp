import { createClient } from '@supabase/supabase-js';
import * as dotenv from 'dotenv';

dotenv.config();

const supabaseUrl = process.env.VITE_SUPABASE_URL;
const supabaseServiceRoleKey = process.env.VITE_SUPABASE_SERVICE_ROLE_KEY;

if (!supabaseUrl || !supabaseServiceRoleKey) {
  console.error('❌ Missing required environment variables:');
  console.error('- VITE_SUPABASE_URL:', supabaseUrl ? '✅' : '❌');
  console.error('- VITE_SUPABASE_SERVICE_ROLE_KEY:', supabaseServiceRoleKey ? '✅' : '❌');
  process.exit(1);
}

const supabase = createClient(supabaseUrl, supabaseServiceRoleKey, {
  auth: {
    autoRefreshToken: false,
    persistSession: false,
  },
});

const args = process.argv.slice(2);

const usage = () => {
  console.log(`
🏥 Create Hospital Admin User

Usage:
  npm run create-hospital-admin -- "<email>" "<password>" "<full_name>" "<hospital_name>" "<hospital_code>"

Example:
  npm run create-hospital-admin -- "admin@rsharapankita.id" "password123" "Ahmad Admin" "RS Harapan Kita" RSHK

Arguments:
  email           - Admin email address
  password        - Password for the admin
  full_name       - Full name of the admin
  hospital_name   - Name of the hospital
  hospital_code   - Unique code for the hospital (e.g., RSHK)
`);
  process.exit(1);
};

if (args.length < 5) {
  console.log('❌ Missing arguments. Expected 5 arguments.');
  usage();
}

const email = args[0];
const password = args[1];
const fullName = args[2];
const hospitalName = args[3];
const hospitalCode = args[4];

async function createHospitalAdmin() {
  console.log('🚀 Creating hospital admin user...\n');

  try {
    // 1. Check if user already exists
    const { data: existingUsers, error: listError } = await supabase.auth.admin.listUsers();

    if (listError) {
      console.error('❌ Error checking existing users:', listError.message);
      return;
    }

    const existingUser = existingUsers.users.find(user => user.email === email);

    if (existingUser) {
      console.log('⚠️  User already exists!');
      console.log(`📧 Email: ${email}`);
      console.log(`🆔 User ID: ${existingUser.id}`);
      
      // Update user metadata with hospital info
      const { error: updateError } = await supabase.auth.admin.updateUserById(existingUser.id, {
        user_metadata: {
          full_name: fullName,
          hospital_name: hospitalName,
          hospital_code: hospitalCode,
          role: 'hospital_admin',
          is_hospital_admin: true,
        }
      });

      if (updateError) {
        console.error('❌ Error updating user metadata:', updateError.message);
      } else {
        console.log('✅ User metadata updated with hospital info');
      }
      return;
    }

    // 2. Create the user
    const nameParts = fullName.split(' ');
    const firstName = nameParts[0] || '';
    const lastName = nameParts.slice(1).join(' ') || '';

    const { data: user, error } = await supabase.auth.admin.createUser({
      email,
      password,
      email_confirm: true,
      user_metadata: {
        full_name: fullName,
        first_name: firstName,
        last_name: lastName,
        hospital_name: hospitalName,
        hospital_code: hospitalCode,
        role: 'hospital_admin',
        is_hospital_admin: true,
      },
    });

    if (error) {
      console.error('❌ Error creating user:', error.message);
      return;
    }

    console.log('✅ Hospital admin created successfully!');
    console.log('');
    console.log('📋 Details:');
    console.log(`   Email:          ${email}`);
    console.log(`   Password:       ${password}`);
    console.log(`   Name:           ${fullName}`);
    console.log(`   Hospital:       ${hospitalName} (${hospitalCode})`);
    console.log(`   Role:           hospital_admin`);
    console.log(`   🆔 User ID:     ${user.user.id}`);
    console.log('');
    console.log('💡 The user can now log in to the Hospital Admin panel.');

  } catch (error) {
    console.error('❌ Unexpected error:', error.message);
  }
}

createHospitalAdmin();
