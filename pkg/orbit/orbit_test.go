package orbit

import (
	"os"
	"strings"
	"testing"

	"github.com/stretchr/testify/require"

	"github.com/grafana/grafana/pkg/tests/testsuite"
)

func TestMain(m *testing.M) {
	testsuite.Run(m)
}

func TestAPIVersionMatchesVersionFile(t *testing.T) {
	b, err := os.ReadFile("../../.orbit/VERSION")
	require.NoError(t, err)
	require.Equal(t, strings.TrimSpace(string(b)), APIVersion, "set APIVersion in pkg/orbit/orbit.go to .orbit/VERSION")
}
