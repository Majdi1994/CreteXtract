import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { BookOpen, Target, Eye, Code, Mail, Sparkles } from "lucide-react"
import { Link } from "react-router-dom"

const PLATFORM_VERSION = "1.0.0"
const CREATOR_NAME = "Majdi Flah, P.Eng. M.E.Sc., PhD Candidate"
const PARTNER_NAME = "Dhia Hassen"

export default function About() {
  return (
    <div className="h-full bg-background">
      <div className="border-b border-border bg-card px-6 py-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground">About CreteXtract</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Our story, mission, vision, and how we differ from general-purpose AI
          </p>
        </div>
      </div>

      <div className="p-6 max-w-4xl mx-auto space-y-8">
        {/* Story */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <BookOpen className="h-5 w-5 text-primary" />
              Our Story
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-muted-foreground">
            <p>
              CreteXtract was built to turn unstructured documents (PDFs, web pages, research papers) into
              clean, structured data you can trust. We saw researchers and teams spending hours copying
              tables by hand or wrestling with generic chatbots that couldn’t follow a schema or validate
              outputs. We built a platform where you define the schema, the rules, and the LLM; the system
              handles crawling, extraction, and quality checks so you stay in control of your data.
            </p>
            <p>
              From academic literature to internal reports, CreteXtract helps you go from “documents
              everywhere” to “tables ready for analysis” without losing traceability or quality.
            </p>
          </CardContent>
        </Card>

        {/* Mission */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <Target className="h-5 w-5 text-primary" />
              Mission
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              To give every team and researcher a reliable, auditable way to extract structured data from
              unstructured sources, using the LLMs they trust, the schemas they define, and validation
              rules they control, so that data collection scales without sacrificing quality or transparency.
            </p>
          </CardContent>
        </Card>

        {/* Vision */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <Eye className="h-5 w-5 text-primary" />
              Vision
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              A world where turning PDFs and web content into analysis-ready datasets is as straightforward
              as defining a table and pressing run, with full visibility into sources, prompts, and
              validation, and without lock-in to a single model or vendor.
            </p>
          </CardContent>
        </Card>

        {/* How we're different from ChatGPT */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <Sparkles className="h-5 w-5 text-primary" />
              How CreteXtract Differs from ChatGPT (and other general chatbots)
            </CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="space-y-2 text-sm text-muted-foreground list-disc list-inside">
              <li>
                <strong className="text-foreground">Purpose-built for extraction:</strong> We focus on
                turning documents into rows and columns that match your schema. ChatGPT is built for
                conversation and open-ended text, not guaranteed table structure or validation.
              </li>
              <li>
                <strong className="text-foreground">You own the schema and rules:</strong> You define
                columns, prompts, and validation in CreteXtract. The LLM fills your template; we don’t
                guess the shape of your data.
              </li>
              <li>
                <strong className="text-foreground">Traceability and audit:</strong> Every run links
                extracted rows back to source PDFs or URLs. You can see which document produced which
                row, which is critical for research and compliance.
              </li>
              <li>
                <strong className="text-foreground">Your API keys, your models:</strong> Use OpenAI,
                Gemini, Claude, or others. We don’t lock you into one provider; you configure the LLM
                in Config and run extractions under your account.
              </li>
              <li>
                <strong className="text-foreground">Batch and automation:</strong> Upload ZIPs of PDFs,
                run web search or manual links, and process hundreds of sources in one run. ChatGPT is
                session-based and not designed for bulk, schema-driven extraction.
              </li>
            </ul>
          </CardContent>
        </Card>

        {/* Developer information */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <Code className="h-5 w-5 text-primary" />
              Developer Information
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-muted-foreground">
            <p>
              CreteXtract exposes REST APIs for runs, sources, exports, and configuration. You can
              automate uploads, trigger extractions, and pull results programmatically. API keys and
              model settings are managed in the Config tab.
            </p>
            <p>
              For integration details, API reference, and deployment guides, see the project
              documentation or repository. The platform is designed so that power users and
              scripts can drive the same workflows as the UI.
            </p>
          </CardContent>
        </Card>

        {/* Contact us */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <Mail className="h-5 w-5 text-primary" />
              Contact Us
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-muted-foreground">
            <p>
              For support, feature requests, or partnership inquiries, use the{" "}
              <Link to="/" className="text-primary font-medium hover:underline">
                Leave feedback
              </Link>{" "}
              option in the sidebar, or reach out through your institution’s designated channel if
              CreteXtract is deployed internally.
            </p>
            <p>
              We’re committed to making structured data extraction reliable and accessible. We’d
              love to hear how you’re using CreteXtract and how we can improve it.
            </p>
          </CardContent>
        </Card>

        <div className="pt-4 flex flex-col gap-4">
          <p className="text-xs text-muted-foreground">
            CreteXtract Data Collection Platform v{PLATFORM_VERSION}
            {" · "}
            Created by <span className="font-semibold text-foreground">{CREATOR_NAME}</span>
            {PARTNER_NAME && <> and <span className="font-semibold text-foreground">{PARTNER_NAME}</span></>}
          </p>
          <Link
            to="/"
            className="text-sm text-primary font-medium hover:underline"
          >
            ← Back to Dashboard
          </Link>
        </div>
      </div>
    </div>
  )
}
