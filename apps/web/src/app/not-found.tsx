import Link from "next/link";
import { Brand } from "@/components/brand";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <main className="center-page">
      <div className="stack sheet">
        <Brand />
        <h1>Page not found</h1>
        <p>Check the address or start again from LifeSync.</p>
        <Button asChild>
          <Link href="/">Go home</Link>
        </Button>
        <Link href="/demo/dashboard/">Explore the demo</Link>
      </div>
    </main>
  );
}
