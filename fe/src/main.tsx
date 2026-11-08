import { createRoot } from "react-dom/client";
import App from "./App.tsx";
import "./index.css";
import '@fontsource-variable/geist';
import '@fontsource-variable/lora';
import "./workspace.css";
import { installSessionBoundary } from './lib/installSessionBoundary';

const disposeSessionBoundary = installSessionBoundary();
if (import.meta.hot) import.meta.hot.dispose(disposeSessionBoundary);

createRoot(document.getElementById("root")!).render(<App />);
