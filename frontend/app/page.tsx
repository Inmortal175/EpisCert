import { Footer } from "@/components/public/footer";
import { HomeSearch } from "@/components/public/home-search";

export default function HomePage() {
  return (
    <div className="flex min-h-screen flex-col bg-muted/20">
      <main className="flex-1">
        <HomeSearch />
      </main>
      <Footer />
    </div>
  );
}
