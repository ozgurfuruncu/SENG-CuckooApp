SENG-CuckooApp \| Emir Dizman \| 13 December 2026 \| Pre-fix verification

# 1. Scope and contribution

WBS 3.2: GitHub Actions, test reporting and Docker Compose verification. WBS 4.2: support submission evidence and assessed-version verification. PR \#50 enabled Sprint 3 push and pull-request CI, preserved required checks, and published backend HTML/XML coverage and JUnit reports. The PR was merged; its earlier checks passed (10/10).

Initial sprint-3 verification: 7132fcb26a66c07f85aadcd33ee419b97a6a1c3a. Integrated develop verification: ca329a8944bd103e128291439fc9c8d415ec65a9. Local and remote develop matched after testing; working tree was clean. The assessed tag and final submission commit remain subject to team confirmation.

# 2. Automated CI and coverage

CI run 49036115779 completed successfully. The downloaded backend-test-reports artifact contains the following XML results. Unit-only and broader backend results are reported separately, not added together.

| Metric                | Backend suite | Unit-only suite |
|-----------------------|---------------|-----------------|
| Tests / passed        | 82 / 71       | 13 / 13         |
| Failures / errors     | 0 / 0         | 0 / 0           |
| Skipped               | 11            | 0               |
| Lines covered / total | 426 / 435     | 245 / 435       |
| Line coverage         | 97.93%        | 56.32%          |

Both backend measures exceed 50%. Frontend coverage is not measured here; the skipped tests are not counted as passes. Empty evidence package files do not demonstrate evidence functionality.

Sources: https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/50  
https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49036115779

# 3. Infrastructure verification

Docker Engine 29.10.1; Compose configuration validated. Isolated smoke tests passed on both tested revisions. The integrated run verified PostgreSQL connectivity, migration rerun, API readiness, built frontend and volume persistence. Test containers and network were removed. The normal demo stack was rebuilt and all three services reported healthy.

<img src="evidence/sprint-3-devops/media/image1.png" style="width:5.7in;height:3.71949in" />

Figure 1. Integrated Compose smoke test: PASS.

<img src="evidence/sprint-3-devops/media/image2.png" style="width:6.5in;height:1.2149in" />

Figure 2. Healthy database, backend and frontend containers.

Local endpoints: frontend http://localhost:5173; health http://localhost:8000/api/v1/health (status ok, database up). /docs returned Not Found; this is recorded as an observation, not a confirmed defect.

# 4. Live integration verification

Frontend rebuilt with VITE_IDENTITY_API=live. Demo account controls disappeared; the DEMO banner remained. Separate employer and task-taker accounts exercised the workflow. Backend logs confirmed real HTTP requests.

| Scenario                       | Observed result              |
|--------------------------------|------------------------------|
| Registration / login           | 201 / 200 — PASS             |
| Profile / task list            | 200 / 200 — PASS             |
| Invalid task input             | 400 INVALID_INPUT — rejected |
| Valid task creation            | 201 — PASS                   |
| Application                    | 201 — PASS                   |
| Assignment                     | 200 — PASS                   |
| Simulated payment hold         | 200 — PASS                   |
| Evidence submission            | BLOCKED — no control visible |
| Evidence approval / completion | NOT TESTED                   |

<img src="evidence/sprint-3-devops/media/image3.png" style="width:6.5in;height:2.27789in" />

Figure 3. Backend mutation logs confirming successful requests and rejected input.

One login returned 401 before a successful retry; its cause was not established. The initial task description was below the contract minimum of 20 characters; other fields also changed before success, so the exact rejection cause was not isolated.

# 5. Blocking finding and next steps

The assigned task taker could view the task after simulated payment hold, but no evidence submission control was available, including after refresh. Consequently the remaining workflow could not be verified. Demo evidence functions exist in source; live implementation completeness requires investigation. No fix is included in this pre-fix report.

<img src="evidence/sprint-3-devops/media/image4.png" style="width:6.5in;height:3.26889in" />

Figure 4. Assigned task with payment held, but no evidence submission action.

Next steps: coordinate ownership of the evidence fix, implement on a separate branch if agreed, obtain review, rerun CI and Compose tests, and verify evidence submission, approval and completion. Confirm final assessed commit/tag with the team and repeat verification if the revision changes.

# 6. Coverage evidence

<img src="evidence/sprint-3-devops/media/image5.png" style="width:3.2in;height:3.57701in" />

Figure 5. HTML backend coverage report (rounded to 98%).
