# Deploy GBU Resolve from Zero (GitHub + Render)

## 1. Test locally
1. Install Python 3.11 or newer.
2. Open a terminal in the project folder.
3. Run `python server.py`.
4. Open `http://127.0.0.1:8080`.
5. Verify submission, tracking, admin login and status update.

## 2. Upload to GitHub without Git commands
1. Create a GitHub account and choose **New repository**.
2. Name it `gbu-resolve` and create an empty repository.
3. Choose **Add file → Upload files**.
4. Upload the contents inside `gbu_grievance_portal` (not only the ZIP).
5. Commit the files to the `main` branch.

## 3. Deploy on Render
1. Create/sign in to Render.
2. Choose **New → Web Service**.
3. Connect GitHub and select `gbu-resolve`.
4. Choose **Docker** as the runtime. Render detects the included `Dockerfile`.
5. Set the health-check path to `/api/health` if it is not detected from `render.yaml`.
6. Create the service and wait for the build to complete.
7. Open the generated `onrender.com` URL.

## 4. Verify the live site
- Open `/api/health` and check that it returns an OK response.
- Submit a test grievance.
- Track it using the generated Ticket ID and submission email.
- Sign in to Admin and update its status.
- Refresh the student tracking view and confirm the timeline update.

## Important production note
SQLite is suitable for this screening prototype. On hosts with an ephemeral filesystem, database changes can disappear after a restart or redeploy. For a permanent university deployment, use PostgreSQL or attach a persistent disk, move admin credentials to environment variables, enable HTTPS-only secure cookies, and connect a real email service.
