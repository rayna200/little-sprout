import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { getStoredUser, getToken } from "./api/client";
import { RequireAuth } from "./components/RequireAuth";
import LoginPage from "./pages/LoginPage";
import TeacherActivitiesPage from "./pages/teacher/TeacherActivitiesPage";
import TeacherActivityDetailPage from "./pages/teacher/TeacherActivityDetailPage";
import TeacherClassOverviewPage from "./pages/teacher/TeacherClassOverviewPage";
import ParentTaskPage from "./pages/parent/ParentTaskPage";
import AdminPage from "./pages/admin/AdminPage";
import AdminResourcesPage from "./pages/admin/AdminResourcesPage";

function HomeRedirect() {
  const token = getToken();
  const user = getStoredUser();
  if (!token || !user) return <Navigate to="/login" replace />;
  return (
    <Navigate
      to={user.role === "admin" ? "/admin" : "/teacher/activities"}
      replace
    />
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/p/:token" element={<ParentTaskPage />} />
        <Route
          path="/teacher/activities"
          element={
            <RequireAuth role="teacher">
              <TeacherActivitiesPage />
            </RequireAuth>
          }
        />
        <Route
          path="/teacher/activities/:id"
          element={
            <RequireAuth role="teacher">
              <TeacherActivityDetailPage />
            </RequireAuth>
          }
        />
        <Route
          path="/teacher/classes/:id"
          element={
            <RequireAuth role="teacher">
              <TeacherClassOverviewPage />
            </RequireAuth>
          }
        />
        <Route
          path="/admin"
          element={
            <RequireAuth role="admin">
              <AdminPage />
            </RequireAuth>
          }
        />
        <Route
          path="/admin/resources"
          element={
            <RequireAuth role="admin">
              <AdminResourcesPage />
            </RequireAuth>
          }
        />
        <Route path="/" element={<HomeRedirect />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
