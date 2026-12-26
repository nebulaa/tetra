import Link from "next/link";

export default function NotFound() {
  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <h1 className="page-title">No such page</h1>
      <Link href="/" className="btn-primary">Home</Link>
    </div>
  );
}
