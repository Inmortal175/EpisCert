import { Footer } from "@/components/public/footer";
import { HomeSearch } from "@/components/public/home-search";

export default function HomePage() {
  return (
    <div className="flex min-h-screen flex-col">
      <main className="flex flex-1 items-center justify-center p-8">
        <HomeSearch />
      </main>
      <Footer />
    </div>
  );
}
