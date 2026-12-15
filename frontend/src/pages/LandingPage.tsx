import Navbar from "../components/layout/Navbar";
import Footer from "../components/layout/Footer";
import Hero from "../components/landing/Hero";
import ProductPreview from "../components/landing/ProductPreview";
import TechnologyStack from "../components/landing/TechnologyStack";
import Features from "../components/landing/Features";
import CallToAction from "../components/landing/CallToAction";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#0B1120]">
      <Navbar />
      <main>
        <Hero />
        <ProductPreview />
        <TechnologyStack />
        <Features />
        <CallToAction />
      </main>
      <Footer />
    </div>
  );
}
