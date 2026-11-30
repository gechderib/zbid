import { createBrowserRouter } from "react-router-dom";

import { AdminAuctionCreatePage } from "@/features/admin/pages/AdminAuctionCreatePage";
import { AdminAuctionDetailPage } from "@/features/admin/pages/AdminAuctionDetailPage";
import { AdminAuctionsPage } from "@/features/admin/pages/AdminAuctionsPage";
import { AdminDashboardPage } from "@/features/admin/pages/AdminDashboardPage";
import { AdminUsersPage } from "@/features/admin/pages/AdminUsersPage";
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

import { AdminRoute } from "./AdminRoute";
import { NotFoundPage } from "./NotFoundPage";
import { ProtectedRoute } from "./ProtectedRoute";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <MainLayout />,
    children: [
      { index: true, element: <HomePage /> },
      { path: "draws", element: <AuctionsPage /> },
      { path: "draws/:auctionId", element: <AuctionDetailPage /> },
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
    element: <AdminRoute />,
    children: [
      {
        element: <AdminLayout />,
        children: [
          { path: "dashboard", element: <AdminDashboardPage /> },
          { path: "auctions", element: <AdminAuctionsPage /> },
          { path: "auctions/new", element: <AdminAuctionCreatePage /> },
          { path: "auctions/:auctionId", element: <AdminAuctionDetailPage /> },
          { path: "users", element: <AdminUsersPage /> },
        ],
      },
    ],
  },
  { path: "*", element: <NotFoundPage /> },
]);
