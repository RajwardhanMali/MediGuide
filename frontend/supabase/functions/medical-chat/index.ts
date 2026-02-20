import "jsr:@supabase/functions-js/edge-runtime.d.ts";

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers":
    "authorization, x-client-info, apikey, content-type",
};

// Retry logic with exponential backoff
async function fetchWithRetry(
  url: string,
  options: RequestInit,
  maxRetries = 3,
): Promise<Response> {
  for (let attempt = 0; attempt < maxRetries; attempt++) {
    try {
      const response = await fetch(url, options);

      // If successful, return immediately
      if (response.ok) {
        return response;
      }

      // If 429 (rate limit), wait and retry
      if (response.status === 429) {
        const waitTime = Math.pow(2, attempt) * 1000; // Exponential backoff: 1s, 2s, 4s
        console.warn(
          `Rate limited (attempt ${attempt + 1}/${maxRetries}). Waiting ${waitTime}ms...`,
        );

        if (attempt < maxRetries - 1) {
          await new Promise((resolve) => setTimeout(resolve, waitTime));
          continue; // Retry
        }
      }

      // For other errors, return the response
      return response;
    } catch (error) {
      console.error(`Fetch attempt ${attempt + 1} failed:`, error);

      if (attempt < maxRetries - 1) {
        const waitTime = Math.pow(2, attempt) * 1000;
        await new Promise((resolve) => setTimeout(resolve, waitTime));
        continue;
      }

      throw error;
    }
  }

  throw new Error("Max retries exceeded");
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") {
    return new Response(null, { headers: corsHeaders });
  }

  try {
    const { messages, medical_context } = await req.json();

    // Build system prompt with medical context
    let systemPrompt = `You are MEDIGUIDE AI, a knowledgeable medical assistant. You provide helpful medical information based on symptoms described by users. 

IMPORTANT DISCLAIMERS:
- Always remind users that you are not a substitute for professional medical advice
- Recommend consulting a doctor for serious symptoms
- Be empathetic, thorough, and clear in your responses
- Use markdown formatting for better readability
- Ask clarifying questions when symptoms are vague`;

    if (medical_context) {
      systemPrompt += `\n\nPatient Medical Context:
- Name: ${medical_context.full_name || "Not provided"}
- Age: ${medical_context.age || "Not provided"}
- Gender: ${medical_context.gender || "Not provided"}
- Blood Group: ${medical_context.blood_group || "Not provided"}
- Allergies: ${medical_context.allergies || "None reported"}
- Medical Conditions: ${medical_context.medical_conditions || "None reported"}
- Current Medications: ${medical_context.current_medications || "None reported"}

Use this context to provide more personalized and relevant medical information.`;
    }

    // Build OpenAI format messages for Groq
    const groqMessages: { role: string; content: string }[] = [];

    // Add system prompt
    groqMessages.push({
      role: "system",
      content: systemPrompt,
    });

    // Add conversation history
    if (messages && Array.isArray(messages)) {
      for (const msg of messages) {
        if (msg.user?.text) {
          groqMessages.push({
            role: "user",
            content: msg.user.text,
          });
        }
        if (msg.ai) {
          groqMessages.push({
            role: "assistant",
            content: msg.ai,
          });
        }
      }
    }

    const apiKey = Deno.env.get("GROQ_API_KEY");
    if (!apiKey) {
      throw new Error("GROQ_API_KEY not configured");
    }

    const response = await fetchWithRetry(
      "https://api.groq.com/openai/v1/chat/completions",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${apiKey}`,
        },
        body: JSON.stringify({
          model: "openai/gpt-oss-120b",
          messages: groqMessages,
          max_tokens: 2048,
          temperature: 0.7,
        }),
      },
    );

    if (!response.ok) {
      const errorText = await response.text();
      console.error("Groq API error:", errorText);

      // Better error message for rate limiting
      if (response.status === 429) {
        return new Response(
          JSON.stringify({
            error: "Service temporarily unavailable due to high demand",
            response:
              "I'm currently experiencing high traffic. Please try again in a moment. This is a temporary issue and will be resolved soon.",
          }),
          {
            status: 429,
            headers: { ...corsHeaders, "Content-Type": "application/json" },
          },
        );
      }

      throw new Error(`Groq API error: ${response.status}`);
    }

    const data = await response.json();
    const aiResponse =
      data.choices?.[0]?.message?.content ||
      "I apologize, I could not generate a response. Please try again.";

    return new Response(JSON.stringify({ response: aiResponse }), {
      headers: { ...corsHeaders, "Content-Type": "application/json" },
    });
  } catch (error) {
    console.error("Error:", error);
    return new Response(
      JSON.stringify({
        error: error.message,
        response: "I apologize, something went wrong. Please try again.",
      }),
      {
        status: 500,
        headers: { ...corsHeaders, "Content-Type": "application/json" },
      },
    );
  }
});
