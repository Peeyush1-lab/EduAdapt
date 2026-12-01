import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./hooks/useAuth";
import Layout from "./components/Layout";
import { LoginPage, RegisterPage } from "./modules/auth/AuthPages";
import Dashboard from "./modules/analytics/Dashboard";
import DocumentsPage from "./modules/documents/DocumentsPage";
import QuestionsPage from "./modules/question_generation/QuestionsPage";
import AssessmentsPage from "./modules/assessments/AssessmentsPage";
import TakeAssessmentPage from "./modules/assessments/TakeAssessmentPage";
import ResultPage from "./modules/assessments/ResultPage";
import LearningPage from "./modules/learning/LearningPage";

function Protected({ role, children }) {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (role && user.role !== role) return <Navigate to="/" replace />;
  return children;
}

export default function App() {
  const { user } = useAuth();
  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/" replace /> : <LoginPage />} />
      <Route path="/register" element={user ? <Navigate to="/" replace /> : <RegisterPage />} />
      <Route element={<Protected><Layout /></Protected>}>
        <Route index element={<Dashboard />} />
        <Route path="documents" element={<Protected role="teacher"><DocumentsPage /></Protected>} />
        <Route path="questions" element={<Protected role="teacher"><QuestionsPage /></Protected>} />
        <Route path="assessments" element={<AssessmentsPage />} />
        <Route path="assessments/:id/take" element={<Protected role="student"><TakeAssessmentPage /></Protected>} />
        <Route path="results/:attemptId" element={<ResultPage />} />
        <Route path="learning" element={<Protected role="student"><LearningPage /></Protected>} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
