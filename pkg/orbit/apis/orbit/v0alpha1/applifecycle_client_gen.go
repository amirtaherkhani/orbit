package v0alpha1

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"

	"github.com/grafana/grafana-app-sdk/resource"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
)

type AppLifecycleClient struct {
	client *resource.TypedClient[*AppLifecycle, *AppLifecycleList]
}

func NewAppLifecycleClient(client resource.Client) *AppLifecycleClient {
	return &AppLifecycleClient{
		client: resource.NewTypedClient[*AppLifecycle, *AppLifecycleList](client, AppLifecycleKind()),
	}
}

func NewAppLifecycleClientFromGenerator(generator resource.ClientGenerator) (*AppLifecycleClient, error) {
	c, err := generator.ClientFor(AppLifecycleKind())
	if err != nil {
		return nil, err
	}
	return NewAppLifecycleClient(c), nil
}

func (c *AppLifecycleClient) Get(ctx context.Context, identifier resource.Identifier) (*AppLifecycle, error) {
	return c.client.Get(ctx, identifier)
}

func (c *AppLifecycleClient) List(ctx context.Context, namespace string, opts resource.ListOptions) (*AppLifecycleList, error) {
	return c.client.List(ctx, namespace, opts)
}

func (c *AppLifecycleClient) ListAll(ctx context.Context, namespace string, opts resource.ListOptions) (*AppLifecycleList, error) {
	resp, err := c.client.List(ctx, namespace, resource.ListOptions{
		ResourceVersion: opts.ResourceVersion,
		Limit:           opts.Limit,
		LabelFilters:    opts.LabelFilters,
		FieldSelectors:  opts.FieldSelectors,
	})
	if err != nil {
		return nil, err
	}
	for resp.GetContinue() != "" {
		page, err := c.client.List(ctx, namespace, resource.ListOptions{
			Continue:        resp.GetContinue(),
			ResourceVersion: opts.ResourceVersion,
			Limit:           opts.Limit,
			LabelFilters:    opts.LabelFilters,
			FieldSelectors:  opts.FieldSelectors,
		})
		if err != nil {
			return nil, err
		}
		resp.SetContinue(page.GetContinue())
		resp.SetResourceVersion(page.GetResourceVersion())
		resp.SetItems(append(resp.GetItems(), page.GetItems()...))
	}
	return resp, nil
}

func (c *AppLifecycleClient) Create(ctx context.Context, obj *AppLifecycle, opts resource.CreateOptions) (*AppLifecycle, error) {
	// Make sure apiVersion and kind are set
	obj.APIVersion = GroupVersion.Identifier()
	obj.Kind = AppLifecycleKind().Kind()
	return c.client.Create(ctx, obj, opts)
}

func (c *AppLifecycleClient) Update(ctx context.Context, obj *AppLifecycle, opts resource.UpdateOptions) (*AppLifecycle, error) {
	return c.client.Update(ctx, obj, opts)
}

func (c *AppLifecycleClient) Patch(ctx context.Context, identifier resource.Identifier, req resource.PatchRequest, opts resource.PatchOptions) (*AppLifecycle, error) {
	return c.client.Patch(ctx, identifier, req, opts)
}

func (c *AppLifecycleClient) UpdateStatus(ctx context.Context, identifier resource.Identifier, newStatus AppLifecycleStatus, opts resource.UpdateOptions) (*AppLifecycle, error) {
	return c.client.Update(ctx, &AppLifecycle{
		TypeMeta: metav1.TypeMeta{
			Kind:       AppLifecycleKind().Kind(),
			APIVersion: GroupVersion.Identifier(),
		},
		ObjectMeta: metav1.ObjectMeta{
			ResourceVersion: opts.ResourceVersion,
			Namespace:       identifier.Namespace,
			Name:            identifier.Name,
		},
		Status: newStatus,
	}, resource.UpdateOptions{
		Subresource:     "status",
		ResourceVersion: opts.ResourceVersion,
	})
}

func (c *AppLifecycleClient) Delete(ctx context.Context, identifier resource.Identifier, opts resource.DeleteOptions) error {
	return c.client.Delete(ctx, identifier, opts)
}

type CreateAcceptRequest struct {
	Body    CreateAcceptRequestBody
	Headers http.Header
}

func (c *AppLifecycleClient) CreateAccept(ctx context.Context, identifier resource.Identifier, request CreateAcceptRequest) (*CreateAcceptResponse, error) {
	body, err := json.Marshal(request.Body)
	if err != nil {
		return nil, fmt.Errorf("unable to marshal body to JSON: %w", err)
	}
	resp, err := c.client.SubresourceRequest(ctx, identifier, resource.CustomRouteRequestOptions{
		Path:    "/accept",
		Verb:    "POST",
		Body:    io.NopCloser(bytes.NewReader(body)),
		Headers: request.Headers,
	})
	if err != nil {
		return nil, err
	}
	cast := CreateAcceptResponse{}
	err = json.Unmarshal(resp, &cast)
	if err != nil {
		return nil, fmt.Errorf("unable to unmarshal response bytes into CreateAcceptResponse: %w", err)
	}
	return &cast, nil
}
