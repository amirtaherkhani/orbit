package orbit

import (
	"context"

	"k8s.io/apiserver/pkg/authorization/authorizer"

	authlib "github.com/grafana/authlib/types"

	"github.com/grafana/grafana/pkg/apimachinery/identity"
	"github.com/grafana/grafana/pkg/orbit/apis/orbit/v0alpha1"
	"github.com/grafana/grafana/pkg/services/accesscontrol"
	"github.com/grafana/grafana/pkg/services/org"
)

// Orbit's actions have the names Grafana builds for a resource API from the group and the
// resource (pkg/services/authz/rbac/k8s_native_mapping.go), with no scope, because Orbit
// has no permission for a single app. TestFixedRolesMatchGrafanaActions compares the names.
const (
	resourceName = "applifecycles"

	actionRead       = v0alpha1.APIGroup + "/" + resourceName + ":get"
	actionReadStatus = v0alpha1.APIGroup + "/" + resourceName + "/status:get"
	actionAccept     = v0alpha1.APIGroup + "/" + resourceName + "/accept:create"
)

// fixedRoles are Orbit's roles in Grafana's access control: everyone in an
// organisation may read, its administrators may also accept an app.
func fixedRoles() []accesscontrol.RoleRegistration {
	reader := accesscontrol.RoleRegistration{
		Role: accesscontrol.RoleDTO{
			Name:        accesscontrol.FixedRolePrefix + "orbit.applifecycles:reader",
			DisplayName: "App lifecycle reader",
			Description: "Read where each Orbit app stands.",
			Group:       "Orbit",
			Permissions: []accesscontrol.Permission{
				{Action: actionRead},
				{Action: actionReadStatus},
			},
		},
		Grants: []string{string(org.RoleViewer)},
	}
	writer := accesscontrol.RoleRegistration{
		Role: accesscontrol.RoleDTO{
			Name:        accesscontrol.FixedRolePrefix + "orbit.applifecycles:writer",
			DisplayName: "App lifecycle writer",
			Description: "Read where each Orbit app stands, and accept an app after its review.",
			Group:       "Orbit",
			Permissions: accesscontrol.ConcatPermissions(reader.Role.Permissions, []accesscontrol.Permission{
				{Action: actionAccept},
			}),
		},
		Grants: []string{string(org.RoleAdmin)},
	}
	return []accesscontrol.RoleRegistration{reader, writer}
}

// newAuthorizer checks a request against the caller's permissions with Grafana's
// accesscontrol.AccessControl, as pkg/registry/apps/dashvalidator does. Grafana's newer
// AccessClient answers only for the API groups in serviceIdentityTokenPermissions
// (pkg/apimachinery/identity/context.go), a Grafana file that doesn't have Orbit's group.
func newAuthorizer(access accesscontrol.AccessControl) authorizer.Authorizer {
	return authorizer.AuthorizerFunc(func(ctx context.Context, attr authorizer.Attributes) (authorizer.Decision, string, error) {
		if !attr.IsResourceRequest() {
			return authorizer.DecisionNoOpinion, "", nil
		}
		user, err := identity.GetRequester(ctx)
		if err != nil {
			return authorizer.DecisionDeny, "valid user is required", err
		}
		// The permissions are those of the organisation the caller is signed in to. Grafana
		// lets a server administrator name any organisation in the path, so check it here.
		if !authlib.NamespaceMatches(user.GetNamespace(), attr.GetNamespace()) {
			return authorizer.DecisionDeny, "sign in to this organisation first", nil
		}
		action, ok := actionFor(attr)
		if !ok {
			return authorizer.DecisionDeny, "operation not supported", nil
		}
		allowed, err := access.Evaluate(ctx, user, accesscontrol.EvalPermission(action))
		if err != nil {
			return authorizer.DecisionDeny, "permission check failed", err
		}
		if !allowed {
			return authorizer.DecisionDeny, "insufficient permissions: " + action + " required", nil
		}
		return authorizer.DecisionAllow, "", nil
	})
}

// actionFor returns the action a request needs. Everything not named here is refused.
func actionFor(attr authorizer.Attributes) (string, bool) {
	if attr.GetResource() != resourceName {
		return "", false
	}
	switch attr.GetSubresource() + ":" + attr.GetVerb() {
	case ":get", ":list", ":watch":
		return actionRead, true
	case "status:get":
		return actionReadStatus, true
	case "accept:create":
		return actionAccept, true
	default:
		return "", false
	}
}
