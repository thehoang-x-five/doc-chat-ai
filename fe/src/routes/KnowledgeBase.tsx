import { Navigate, useLocation } from 'react-router-dom';

/** Preserve shared links while management lives in the Sources sidebar. */
export default function KnowledgeBase() {
  const { search } = useLocation();
  const params = new URLSearchParams(search);
  params.set('materials', '1');
  return <Navigate replace to={`/chat?${params}`} />;
}
