"use client";
import RetakeCenter from "@/components/RetakeCenter";
import Shell from "@/components/Shell";
import StaffNav from "@/components/StaffNav";
import { useSession } from "@/lib/session";

/** Administrators: give a retake or extra time to any student, under conditions, and see or take back what was given. */
export default function RetakesPage() {
  const { user } = useSession();
  const admin = user?.role === "admin" || user?.role === "super_admin";
  return (
    <Shell bare title="Retake & extra time">
      <StaffNav />
      {admin ? <RetakeCenter /> : <p>Only administrators can give retakes or extra time.</p>}
    </Shell>
  );
}
