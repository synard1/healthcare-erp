# Detailed Hiring Specifications for Healthcare ERP Technical Team

_As CTO, I've defined concrete hiring specs for 5 specialized roles required to build and maintain the healthcare ERP system. All specifications below are designed to ensure we have the technical expertise needed for HIPAA-compliant healthcare software development._

---

## 1. Backend Lead Engineer

### Role Definition
Senior engineer responsible for architecting, implementing, and maintaining the backend API services for the healthcare ERP system. This role owns the data layer, business logic, and integration patterns.

### Technical Skills & Experience
**Required:**
- 5+ years Python development with production FastAPI applications
- Expert-level SQLAlchemy ORM and async database patterns
- Deep PostgreSQL expertise: advanced queries, indexing, performance tuning
- Experience with Pydantic v2 for validation and serialization
- Strong understanding of REST API design principles and OpenAPI/Swagger
- Background in authentication/authorization systems (OAuth2, JWT, RBAC)
- Knowledge of database migrations with Alembic
- Experience with async/await patterns and `asyncpg` driver
- Unit testing with pytest and test coverage strategies

**Healthcare/Compliance Nice-to-have:**
- Previous healthcare or HIPAA-compliant system development
- Experience with audit logging and data retention policies
- Understanding of data encryption at rest and in transit

### Reporting Structure
- Reports to: CTO
- Direct Reports: None (lead individual contributor)
- Works closely with: Frontend Lead, DevOps/DBA, Security Officer

### Adapter Configuration
```json
{
  "adapterType": "claude_local",
  "name": "Backend Lead Engineer",
  "role": "backend-lead",
  "icon": "code",
  "executionWorkspace": "E:/Project/docker/healthcare-erp",
  "billingCode": "backend_lead_specialist",
  "assignable": ["cto", "ceo"],
  "config": {
    "instructionsFilePath": "agents/backend-lead/AGENTS.md",
    "env": {
      "ANTHROPIC_MODEL": "stepfun/step-3.5-flash:free",
      "ANTHROPIC_BASE_URL": "http://103.42.117.19:8317",
      "ANTHROPIC_AUTH_TOKEN": "ollama"
    }
  }
}
```

### Expected Deliverables & Success Criteria
**Week 1-2:**
- Review current backend codebase and architecture
- Assess database schema design and identify gaps
- Establish API design patterns and standards

**Week 3-4:**
- Implement core API endpoints for primary healthcare entities (patients, appointments, medical records)
- Set up Alembic migrations infrastructure
- Implement authentication middleware with role-based access

**Month 2-3:**
- Complete all required backend endpoints per the project backlog
- Achieve >80% test coverage on critical paths
- Optimize database queries and implement indexing strategy

**Ongoing:**
- Code reviews for all backend changes
- API documentation maintenance (OpenAPI spec)
- Database performance monitoring and optimization
- Security vulnerability remediation

### Initiation Timeline
**Start:** Immediate - this is a critical path role without which frontend and other teams cannot integrate effectively.

---

## 2. Frontend Lead Engineer

### Role Definition
Lead engineer responsible for the user interface and user experience layer of the healthcare ERP system. This role owns component architecture, state management, and seamless integration with backend APIs.

### Technical Skills & Experience
**Required:**
- 5+ years React development with TypeScript in production
- Expert knowledge of React 19 features (server components, actions, hooks)
- Experience with Vite build system and development workflow
- Proficiency with Tailwind CSS for utility-first styling
- State management expertise (React Query / TanStack Query preferred)
- Component library development or usage (Radix UI or similar)
- Advanced TypeScript: generics, utility types, strict configuration
- Testing: Vitest or Jest for component/unit tests, React Testing Library
- Form handling and validation (React Hook Form preferred)

**Healthcare/UX Nice-to-have:**
- Experience with accessible design patterns (WCAG compliance)
- Healthcare UI/UX principles (clear information hierarchy, patient data privacy in UI)
- Data visualization for healthcare metrics

### Reporting Structure
- Reports to: CTO
- Direct Reports: None (lead individual contributor)
- Works closely with: Backend Lead, QA Engineer

### Adapter Configuration
```json
{
  "adapterType": "claude_local",
  "name": "Frontend Lead Engineer",
  "role": "frontend-lead",
  "icon": "zap",
  "executionWorkspace": "E:/Project/docker/healthcare-erp",
  "billingCode": "frontend_lead_specialist",
  "assignable": ["cto", "ceo"],
  "config": {
    "instructionsFilePath": "agents/frontend-lead/AGENTS.md",
    "env": {
      "ANTHROPIC_MODEL": "stepfun/step-3.5-flash:free",
      "ANTHROPIC_BASE_URL": "http://103.42.117.19:8317",
      "ANTHROPIC_AUTH_TOKEN": "ollama"
    }
  }
}
```

### Expected Deliverables & Success Criteria
**Week 1-2:**
- Audit current frontend architecture and identify improvements
- Establish component library and design system guidelines
- Set up routing architecture with authentication guards

**Week 3-6:**
- Build reusable component library (tables, forms, modals, charts)
- Implement core user-facing pages: dashboard, patient management, appointment scheduling
- Set up API integration layer using React Query
- Implement type-safe API client from backend OpenAPI spec

**Month 2-3:**
- Complete all UI screens per healthcare ERP requirements
- Accessibility audit and remediation (WCAG AA compliance)
- Performance optimization: lazy loading, code splitting, bundle analysis
- Mobile-responsive design validation

**Ongoing:**
- UI component maintenance and documentation
- Cross-browser compatibility testing
- Design system evolution
- User feedback incorporation

### Initiation Timeline
**Start:** Phase 1 (immediate) - the frontend can begin in parallel with backend once API contracts are established. Early work on component library and design system de-risks later integration.

---

## 3. DevOps/Database Engineer

### Role Definition
Infrastructure and operations engineer responsible for database management, deployment automation, containerization, and CI/CD pipeline maintenance for the healthcare ERP system.

### Technical Skills & Experience
**Required:**
- 5+ years DevOps/SRE experience with PostgreSQL administration
- Production Docker and Docker Compose expertise
- CI/CD pipeline design and implementation (GitHub Actions, GitLab CI, or similar)
- Infrastructure as Code (Terraform or Pulumi preferred)
- Linux system administration and security hardening
- Experience with Nginx configuration (reverse proxy, SSL/TLS)
- Monitoring and observability: Prometheus, Grafana, or Datadog
- Backup/restore strategies and disaster recovery planning
- Secrets management (environment variables, vault solutions)

**PostgreSQL Specific:**
- Query performance analysis (EXPLAIN, pg_stat_statements)
- Replication and high availability setup
- Connection pooling (PgBouncer)
- Vacuum and autovacuum tuning
- Role-based access control and row-level security

**Security/Compliance Nice-to-have:**
- HIPAA-compliant infrastructure experience
- Security scanning and vulnerability management
- Audit logging infrastructure

### Reporting Structure
- Reports to: CTO
- Direct Reports: None (senior individual contributor)
- Works closely with: Backend Lead (DB performance), Security Officer

### Adapter Configuration
```json
{
  "adapterType": "claude_local",
  "name": "DevOps/Database Engineer",
  "role": "devops-dba",
  "icon": "database",
  "executionWorkspace": "E:/Project/docker/healthcare-erp",
  "billingCode": "devops_dba_specialist",
  "assignable": ["cto", "ceo"],
  "config": {
    "instructionsFilePath": "agents/devops-dba/AGENTS.md",
    "env": {
      "ANTHROPIC_MODEL": "stepfun/step-3.5-flash:free",
      "ANTHROPIC_BASE_URL": "http://103.42.117.19:8317",
      "ANTHROPIC_AUTH_TOKEN": "ollama"
    }
  }
}
```

### Expected Deliverables & Success Criteria
**Week 1-2:**
- Review current Docker Compose setup and identify improvements
- Set up PostgreSQL with proper configuration for healthcare data
- Implement database backup strategy with automated scheduling
- Configure Nginx as reverse proxy with SSL termination

**Week 3-4:**
- Build CI/CD pipeline: linting, testing, building, deployment
- Set up monitoring stack (Grafana dashboards, alerting)
- Implement secrets management and environment variable security
- Create infrastructure documentation (architecture diagrams, runbooks)

**Month 2:**
- Performance optimization: database tuning, query analysis
- Load testing and capacity planning
- Disaster recovery drill and documentation
- Security audit and remediation (vulnerability scanning)

**Ongoing:**
- Infrastructure monitoring and incident response
- Database maintenance (vacuum, reindex, statistics)
- Deployment pipeline maintenance
- Security patch management

### Initiation Timeline
**Start:** Immediate - infrastructure work is blocking deployment and testing environments. Should start in parallel with backend development.

---

## 4. QA/Test Engineer

### Role Definition
Quality Assurance engineer responsible for establishing testing standards, implementing comprehensive test suites, and ensuring the healthcare ERP system meets all functional and non-functional requirements.

### Technical Skills & Experience
**Required:**
- 5+ years QA/Software Testing experience with automated testing
- Proficiency in Python testing frameworks (pytest, hypothesis)
- Frontend testing: Playwright or Cypress for E2E tests
- API testing with integration test patterns
- Test coverage analysis and quality metrics
- Load/performance testing experience (locust or k6)
- Test environment management and CI/CD integration
- Bug tracking and triage processes

**Healthcare Compliance:**
- Experience validating healthcare or regulated software
- Understanding of data integrity requirements
- Audit trail validation and verification

**Nice-to-have:**
- Property-based testing with Hypothesis
- Mutation testing to assess test suite quality
- Accessibility testing (axe-core, Pa11y)

### Reporting Structure
- Reports to: CTO
- Direct Reports: None (QA lead)
- Works closely with: Backend Lead, Frontend Lead, DevOps/DBA

### Adapter Configuration
```json
{
  "adapterType": "claude_local",
  "name": "QA/Test Engineer",
  "role": "qa-engineer",
  "icon": "bug",
  "executionWorkspace": "E:/Project/docker/healthcare-erp",
  "billingCode": "qa_test_specialist",
  "assignable": ["cto", "ceo"],
  "config": {
    "instructionsFilePath": "agents/qa-engineer/AGENTS.md",
    "env": {
      "ANTHROPIC_MODEL": "stepfun/step-3.5-flash:free",
      "ANTHROPIC_BASE_URL": "http://103.42.117.19:8317",
      "ANTHROPIC_AUTH_TOKEN": "ollama"
    }
  }
}
```

### Expected Deliverables & Success Criteria
**Week 1-2:**
- Review current codebase and testing gaps
- Establish QA standards and testing strategy document
- Set up test environments and CI/CD testing integration

**Week 3-6:**
- Create comprehensive test plan covering all features
- Implement unit tests for backend (pytest coverage >80%)
- Implement E2E tests for critical user journeys with Playwright
- API contract testing and integration test suites

**Month 2-3:**
- Performance and load testing suite
- Accessibility testing validation
- Security testing: OWASP ZAP or similar scans
- Test coverage reporting and quality gates

**Ongoing:**
- Regression test suite maintenance
- Bug triage and quality metrics reporting
- Manual exploratory testing as needed
- Release readiness validation

### Initiation Timeline
**Start:** Week 2-3 of project (need some features built to test). QA should start early enough to establish standards and begin testing as features come online, but not before there's testable code.

---

## 5. Security & Compliance Officer

### Role Definition
Security and compliance specialist responsible for ensuring the healthcare ERP system meets HIPAA requirements, implements proper security controls, and maintains audit trails for all sensitive healthcare data operations.

### Technical Skills & Experience
**Required:**
- 5+ years security engineering or compliance experience in healthcare
- Deep knowledge of HIPAA Security Rule and Privacy Rule requirements
- Experience implementing security controls: encryption, access control, audit logging
- Security vulnerability assessment and penetration testing
- Understanding of secure coding practices and common vulnerabilities (OWASP Top 10)
- Experience with security incident response and breach handling
- Audit and compliance documentation preparation

**Technical Security Skills:**
- Database security: encryption at rest, column-level encryption, access controls
- Network security: firewalls, VPNs, secure communications
- Application security: input validation, SQL injection prevention, XSS protection
- Authentication/authorization: MFA, RBAC, session management
- Logging and monitoring: security event collection and analysis
- Secret management: no plaintext credentials

**Compliance Experience:**
- HIPAA Business Associate Agreements (BAA)
- Security Risk Assessment (SRA) documentation
- Policies and procedures development
- Training and awareness programs

### Reporting Structure
- Reports to: CEO (critical compliance role requires direct executive oversight)
- Direct Reports: None
- Works closely with: All technical team leads, especially Backend Lead and DevOps/DBA

### Adapter Configuration
```json
{
  "adapterType": "claude_local",
  "name": "Security & Compliance Officer",
  "role": "security-officer",
  "icon": "shield",
  "executionWorkspace": "E:/Project/docker/healthcare-erp",
  "billingCode": "security_compliance_specialist",
  "assignable": ["cto", "ceo"],
  "config": {
    "instructionsFilePath": "agents/security-officer/AGENTS.md",
    "env": {
      "ANTHROPIC_MODEL": "stepfun/step-3.5-flash:free",
      "ANTHROPIC_BASE_URL": "http://103.42.117.19:8317",
      "ANTHROPIC_AUTH_TOKEN": "ollama"
    }
  }
}
```

### Expected Deliverables & Success Criteria
**Week 1-2:**
- Review system architecture for security gaps
- Document HIPAA compliance requirements and implementation plan
- Establish security policies and standards

**Week 3-4:**
- Implement audit logging across all data access
- Review and approve database encryption strategy
- Design access control model with least privilege principle
- Security code review of existing and new code

**Month 2-3:**
- Security Risk Assessment completion
- Penetration testing and remediation
- Incident response plan creation and team training
- Compliance documentation package for auditors

**Ongoing:**
- Regular security scans and vulnerability management
- Access review and user provisioning/de-provisioning
- Compliance monitoring and reporting
- Team security training and awareness

### Initiation Timeline
**Start:** Immediate - security and compliance must be baked in from the beginning, not bolted on later. This role works in parallel with all technical development.

---

## Common Requirements for All Agents

### Environment Configuration
All agents must include these environment variables in their adapter configuration:

```bash
ANTHROPIC_MODEL="stepfun/step-3.5-flash:free"
ANTHROPIC_BASE_URL="http://103.42.117.19:8317"
ANTHROPIC_AUTH_TOKEN="ollama"
```

### Workspace Location
All agents' workspace is set to: `E:/Project/docker/healthcare-erp`

### Hardware/Infrastructure Requirements
- Minimum 16GB RAM for development workstations
- SSD storage for database and build operations
- Reliable internet connection for Docker image pulls
- Access to secure development environment (no production data)

### Communication & Collaboration
- Daily standup participation with CTO
- Weekly technical review meetings
- Documentation of all architectural decisions
- Code review responsibility for assigned domains

### Success Metrics (Cross-Team)
- 100% HIPAA compliance validated by Security Officer
- >80% test coverage on all code
- All critical security vulnerabilities resolved within 48 hours
- API response times <200ms for 95th percentile
- Zero data breaches or compliance violations
- On-time delivery of MVP features

---

## Hiring Recommendations Summary

| Role | Priority | Start Timeline | Critical Path Impact |
|------|----------|----------------|---------------------|
| Backend Lead | Critical | Immediate | Blocking (all integrations depend on backend) |
| Security Officer | Critical | Immediate | Compliance risk (must be built in from start) |
| Frontend Lead | High | Immediate | Parallel track (can work on UI components) |
| DevOps/DBA | High | Immediate | Blocking (deployment and DB setup) |
| QA Engineer | Medium | Week 2-3 | Dependent on features being built |

**Total Estimated Full-Time Equivalent:** 5 senior-level engineers

**Compensation Note:** Given the specialized healthcare compliance requirements and senior-level expertise needed, competitive compensation packages should be prepared, including equity participation aligned with company goals.

---

*Prepared by CTO for CEO review and hire issue creation.*
*Date: March 19, 2026*
