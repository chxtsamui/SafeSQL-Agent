import { Navigate, Outlet, Route, Routes } from "react-router-dom";

import AppLayout from "./components/AppLayout";
import { getStoredToken } from "./api/auth";
import ApprovalPage from "./pages/ApprovalPage";
import AuditPage from "./pages/AuditPage";
import LoginPage from "./pages/LoginPage";
import QueryPage from "./pages/QueryPage";
import SkillPage from "./pages/SkillPage";

function RequireAuth() {
  if (!getStoredToken()) {
    return <Navigate to="/login" replace />;
  }
  return <Outlet />;
}

function LoginRoute() {
  if (getStoredToken()) {
    return <Navigate to="/query" replace />;
  }
  return <LoginPage />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginRoute />} />
      <Route element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          <Route index element={<Navigate to="/query" replace />} />
          <Route path="/query" element={<QueryPage />} />
          <Route path="/approvals" element={<ApprovalPage />} />
          <Route path="/audit" element={<AuditPage />} />
          <Route path="/skills" element={<SkillPage />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/query" replace />} />
    </Routes>
  );
}
