import { Footer } from "@/components/public/footer";
import { TokenVerification } from "@/components/public/token-verification";

export default async function VerifyTokenPage({
  params,
}: {
  params: Promise<{ token: string }>;
}) {
  const { token } = await params;

  return (
    <div className="flex min-h-screen flex-col">
      <main className="flex flex-1 items-center justify-center p-8">
        <TokenVerification token={token} />
      </main>
      <Footer />
    </div>
  );
}
