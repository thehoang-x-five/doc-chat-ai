import { defineConfig } from "vite";
import react from "@vitejs/plugin-react-swc";
import path from "path";
import { componentTagger } from "lovable-tagger";

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => ({
  server: {
    host: "::",
    port: 8080,
  },
  plugins: [react(), mode === "development" && componentTagger()].filter(Boolean),
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (!id.includes("node_modules")) return undefined;
          if (id.includes("react-markdown") || id.includes("remark-") || id.includes("rehype-") || id.includes("unified") || id.includes("micromark")) return "vendor-markdown";
          if (id.includes("pdfjs-dist") || id.includes("react-pdf") || id.includes("docx-preview")) return "vendor-document-viewer";
          if (id.includes("recharts") || id.includes("d3-")) return "vendor-charts";
          if (id.includes("framer-motion")) return "vendor-motion";
          if (id.includes("react-syntax-highlighter") || id.includes("highlight.js") || id.includes("refractor")) return "vendor-syntax";
          if (id.includes("katex")) return "vendor-math";
          if (id.includes("lucide-react")) return "vendor-icons";
          if (id.includes("react-hook-form") || id.includes("@hookform") || id.includes("zod")) return "vendor-forms";
          if (id.includes("date-fns")) return "vendor-date";
          if (id.includes("embla-carousel")) return "vendor-carousel";
          if (id.includes("@radix-ui") || id.includes("cmdk") || id.includes("vaul")) return "vendor-ui";
          if (id.includes("@tanstack/react-query") || id.includes("zustand")) return "vendor-state";
          if (id.includes("react-dom") || id.includes("react-router") || /node_modules[\\/]react[\\/]/.test(id)) return "vendor-react";
          return "vendor-misc";
        },
      },
    },
  },
}));
