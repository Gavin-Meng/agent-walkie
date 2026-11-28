//go:build ignore

// Copy this experiment driver into the audited Voxt module and build it there.
package main

import (
	"bufio"
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"net/http"
	"os"
	"strings"
	"time"
	"unicode"

	"github.com/sgl-project/sglang-omni/Voxt/internal/compose"
	"github.com/sgl-project/sglang-omni/Voxt/internal/llm"
)

const conservative = "Preserve the original wording. Remove only definite spoken fillers. Keep all negations, identifiers, paths, numbers, target sessions and earlier constraints. Preserve uncertain words verbatim. Return the input exactly if it is clear. Return only the transcript."

type row struct {
	ID, Text string
}

func clean(backend *llm.OpenAI, source string, custom bool) (string, int, int, error) {
	language, other := "en", "zh"
	if strings.IndexFunc(source, func(r rune) bool { return unicode.Is(unicode.Han, r) }) >= 0 {
		language, other = "zh", "en"
	}
	in := compose.Input{Task: compose.Transcribe, Cleanup: true, Text: source,
		MainLanguage: language, OtherLanguages: []string{other}}
	if custom {
		in.TaskPrompt = conservative
	}
	parts, err := compose.BuildParts(in)
	if err != nil {
		return source, 0, 0, err
	}
	answers := make([]string, 0, len(parts))
	tokens, calls := 0, 0
	temperature, seed := 0.0, int64(42)
	for _, part := range parts {
		messages := make([]llm.Message, 0, 4)
		for _, message := range part.Messages() {
			messages = append(messages, llm.Message{Role: llm.Role(message.Role), Content: message.Content})
		}
		ctx, stop := context.WithTimeout(context.Background(), 25*time.Second)
		response, outcome := backend.Chat(ctx, llm.Request{Messages: messages, Model: "walkie-optimizer",
			Temperature: &temperature, Seed: &seed, MaxTokens: 120})
		stop()
		calls++
		if outcome != nil {
			return source, tokens, calls, outcome
		}
		tokens += response.Usage.TotalTokens
		answers = append(answers, compose.CleanOutput(response.Text, part.Text, part.Custom()))
	}
	return compose.JoinParts(parts, answers), tokens, calls, nil
}

func main() {
	url := flag.String("url", "", "Loopback chat-completions API root ending in /v1")
	custom := flag.Bool("custom", false, "Use Voxt's custom conservative rules")
	flag.Parse()
	backend := llm.NewOpenAI(llm.Preset{ID: "local", BaseURL: *url, KeyOptional: true, DefaultModel: "walkie-optimizer"}, "",
		&http.Client{Timeout: 26 * time.Second})
	scanner := bufio.NewScanner(os.Stdin)
	encoder := json.NewEncoder(os.Stdout)
	for scanner.Scan() {
		var input row
		if err := json.Unmarshal(scanner.Bytes(), &input); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		started := time.Now()
		text, tokens, calls, err := clean(backend, input.Text, *custom)
		result := map[string]any{"id": input.ID, "text": text, "tokens": tokens, "calls": calls,
			"ms": float64(time.Since(started).Microseconds()) / 1000}
		if err != nil {
			result["error"] = err.Error()
		}
		encoder.Encode(result)
	}
	if scanner.Err() != nil {
		fmt.Fprintln(os.Stderr, scanner.Err())
		os.Exit(1)
	}
}
