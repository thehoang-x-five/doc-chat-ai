import { Navigate, useLocation } from 'react-router-dom';

export default function Analytics() {
  const { search, hash } = useLocation();
  return <Navigate to={`/learning${search}${hash}`} replace />;
}
