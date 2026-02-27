import { BrowserRouter, Routes, Route } from 'react-router-dom';
import App from './App';
import ReviewQueuePage from './pages/ReviewQueuePage';
import RejectionLogPage from './pages/RejectionLogPage';
import SubmitArticlePage from './pages/SubmitArticlePage';

export default function Root() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<App />}>
          <Route index element={<ReviewQueuePage />} />
          <Route path="submit" element={<SubmitArticlePage />} />
          <Route path="rejections" element={<RejectionLogPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
