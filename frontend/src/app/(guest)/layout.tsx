export default function GuestLayout({ children }: { children: React.ReactNode }) {
  return (
    <main className="guest-layout">
      <div className="card">{children}</div>
    </main>
  );
}
