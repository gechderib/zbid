import { QueryClientProvider } from "@tanstack/react-query";
import { RouterProvider } from "react-router-dom";

import { AuthProvider } from "@/features/auth/AuthProvider";
import { TelegramProvider } from "@/features/telegram/TelegramProvider";
import { queryClient } from "@/lib/queryClient";

import { router } from "./routes/router";

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <TelegramProvider>
        <AuthProvider>
          <RouterProvider router={router} />
        </AuthProvider>
      </TelegramProvider>
    </QueryClientProvider>
  );
}
