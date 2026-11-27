import { createBrowserRouter } from "react-router-dom";

import { AdminDashboardPage } from "@/features/admin/pages/AdminDashboardPage";
import { LoginPage } from "@/features/auth/pages/LoginPage";
import { RegisterPage } from "@/features/auth/pages/RegisterPage";
import { AuctionDetailPage } from "@/features/auctions/pages/AuctionDetailPage";
import { AuctionsPage } from "@/features/auctions/pages/AuctionsPage";
import { HomePage } from "@/features/auctions/pages/HomePage";
import { MyBidsPage } from "@/features/bidding/pages/MyBidsPage";
import { FAQPage } from "@/features/legal/pages/FAQPage";
import { PrivacyPage } from "@/features/legal/pages/PrivacyPage";
import { TermsPage } from "@/features/legal/pages/TermsPage";
import { MyPaymentsPage } from "@/features/payments/pages/MyPaymentsPage";
import { PaymentResultPage } from "@/features/payments/pages/PaymentResultPage";
import { ProfilePage } from "@/features/profile/pages/ProfilePage";
import { AdminLayout } from "@/layouts/AdminLayout";
import { MainLayout } from "@/layouts/MainLayout";

import { NotFoundPage } from "./NotFoundPage";
import { ProtectedRoute } from "./ProtectedRoute";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <MainLayout />,
    children: [
      { index: true, element: <HomePage /> },
      { path: "auctions", element: <AuctionsPage /> },
      { path: "auctions/:auctionId", element: <AuctionDetailPage /> },
      { path: "login", element: <LoginPage /> },
      { path: "register", element: <RegisterPage /> },
      { path: "faq", element: <FAQPage /> },
      { path: "terms", element: <TermsPage /> },
      { path: "privacy", element: <PrivacyPage /> },
      { path: "payments/:reference/result", element: <PaymentResultPage /> },
      {
        element: <ProtectedRoute />,
        children: [
          { path: "me", element: <ProfilePage /> },
          { path: "me/bids", element: <MyBidsPage /> },
          { path: "me/payments", element: <MyPaymentsPage /> },
        ],
      },
    ],
  },
  {
    path: "/admin",
    element: <AdminLayout />,
    children: [{ path: "dashboard", element: <AdminDashboardPage /> }],
  },
  { path: "*", element: <NotFoundPage /> },
]);
