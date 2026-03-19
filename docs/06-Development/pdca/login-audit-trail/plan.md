# Plan: User Login Audit Trail

## Hypothesis
Implement comprehensive login audit logging by:
1. Adding explicit logging in auth router for login attempts (both success and failure)
2. Capturing: timestamp, email/username, IP address, user agent, success status, failure reason
3. Leveraging existing activity_logs table and admin/activity-logs endpoint
4. Ensuring superadmin sees all logs, hospital_admin sees only their hospital's logs

This will provide security monitoring, compliance, and forensic capabilities.

## Expected Outcomes (Quantitative)
- 100% of login attempts (successful and failed) logged to activity_logs
- New action types: `auth.login.success`, `auth.login.failure`
- Frontend audit log page displays login events with appropriate filtering
- No performance degradation (< 5ms overhead per login)
- RBAC permissions enforced: superadmin (all hospitals), hospital_admin (own hospital only)

## Risks & Mitigation
| Risk | Impact | Mitigation |
|------|--------|------------|
| Sensitive data in logs | High | Never log passwords; only log metadata |
| Log table growth | Medium | Implement TTL policy (e.g., 90 days) via database job |
| Performance overhead | Medium | Async logging; don't block response |
| IP address privacy | Low | Mask last octet for GDPR compliance |
| Failed login spam | Low | Rate limiting already exists (5/min) |

## Architecture Decisions

### 1. Data Storage Strategy
- Use existing `activity_logs` table (no schema changes needed)
- Action field: `auth.login.success` or `auth.login.failure`
- Details JSON: `{ "email": "...", "user_agent": "...", "failure_reason": "..." }`
- tenant_id: populated from user record if available

### 2. Logging Point
- **Backend**: `backend/app/domain/auth/router.py` login endpoint
- Insert activity log AFTER password verification outcome (success or failure)
- Use Supabase REST API directly to insert log (bypass ORM to avoid session issues)
- Make logging asynchronous (fire-and-forget) to avoid response delay

### 3. Frontend Display
- Existing `/admin/activity-logs` endpoint already supports action filtering
- Add "Auth Login" options to ACTION_OPTIONS dropdown
- Display login events with clear badges (success=green, failure=red)
- Show email/IP in details column

### 4. Permission Model
- Superadmin (`superadmin` role): Can view ALL login logs
- Hospital Admin (`hospital_admin` role): Can view logs for their hospital ONLY
- Enforced in `/admin/activity-logs` endpoint (already exists)
- Requires permission: `admin:audit:read` or `users:users:read`

## Implementation Tasks

### Backend Changes
1. Modify `backend/app/domain/auth/router.py`:
   - Import ActivityLog model or use Supabase REST direct insert
   - After successful login: log with action `auth.login.success`
   - After failed login (password mismatch): log with action `auth.login.failure`
   - Capture: email, IP (from request), user-agent, user_id (if found)

2. Create helper function `log_login_attempt()`:
   - Parameters: email, user_id, success, request, failure_reason=None
   - Build details dict
   - Insert into activity_logs via Supabase REST
   - Handle errors gracefully (logging failure shouldn't break login)

### Frontend Changes
3. Update `frontend/src/pages/admin/audit-log/audit-log-page.tsx`:
   - Add `{ value: 'auth.login.success', label: 'Login Success' }` to ACTION_OPTIONS
   - Add `{ value: 'auth.login.failure', label: 'Login Failure' }` to ACTION_OPTIONS
   - Ensure details column shows email for login events

### Testing
4. Test scenarios:
   - Successful login with correct password → log created with success action
   - Failed login with wrong password → log created with failure action
   - Non-existent user → log created (if possible, though user_id won't exist)
   - Verify hospital_admin only sees their hospital's logs
   - Verify superadmin sees all logs

5. Log retention policy (optional future):
   - Consider adding database cron job to delete logs older than 90 days
   - Document retention policy in security docs

## Rollout Strategy
- Phase 1 (Immediate): Implement backend logging, no frontend changes needed (uses existing endpoint)
- Phase 2 (Next): Update frontend ACTION_OPTIONS to include login events
- Phase 3 (Optional): Add export to CSV functionality for audit logs
- Phase 4 (Optional): Add real-time alerts for suspicious patterns (e.g., 5+ failures in 5 min)

## Acceptance Criteria
- [ ] All login attempts (success/failure) appear in activity_logs table
- [ ] Frontend audit log page shows login events with correct action labels
- [ ] Superadmin can view all hospitals' login logs
- [ ] Hospital admin can only view their hospital's login logs
- [ ] No performance regression (>5ms added to login response time)
- [ ] No errors in logs from the logging function itself
- [ ] Sensitive data (passwords) never logged

## Monitoring
- Check `activity_logs` record count growth rate
- Monitor login endpoint latency (ensure logging doesn't slow down)
- Review error logs for any logging failures

---

**Estimated Implementation Time**: 2-3 hours
**Complexity**: Low-Medium
**Priority**: High (security/compliance)
