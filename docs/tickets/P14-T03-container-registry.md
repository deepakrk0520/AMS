# P14-T03 - ECR Container Registry

## Fifteen images

One for each of the nine services of the shop, for example `order-service`, and `shopsphere-web`, `ams-api`, `ams-web`, `ams-ai`, `prometheus` and `alertmanager`. The last two are the official images with our configuration inside, because Fargate has no folder of the laptop to mount.

## Rules

| Rule | Reason |
|---|---|
| The tag is the commit hash, never `latest` | Everybody can see which code is running |
| Tags cannot be overwritten | Going back to an old tag really goes back |
| Each image is scanned when it arrives | Known security holes are shown in the console |
| Only the last 20 images are kept | Storage costs money |

The registry is part of the `bootstrap` stack, because the images must exist before the containers.

## Code

`infrastructure/terraform/bootstrap/main.tf`, `infrastructure/aws/`

## Known limits

- The scan informs, but does not stop a deployment. That belongs to Phase 15.
- Images are not signed.
