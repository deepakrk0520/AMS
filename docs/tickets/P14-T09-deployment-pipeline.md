# P14-T09 - CI/CD Deployment Pipeline

## Two pipelines

| File | Starts | Does |
|---|---|---|
| `Jenkinsfile` | With each push | Builds and tests. It has no rights on AWS |
| `Jenkinsfile.deploy` | **Only by hand** | Brings a version to AWS |

`Jenkinsfile.deploy` has no trigger, and it stops before each change until a person has read the plan and confirmed it. Exactly this plan is carried out.

## Actions

| Action | Effect |
|---|---|
| `plan` | Shows what a deployment would change. Changes nothing |
| `prepare` | Creates everything without containers, then the databases and users. Before the first deployment, and after a change of `secrets_version` |
| `deploy` | Builds and pushes the images, shows the plan, waits for the confirmation, updates the containers |
| `stop` | Ends all containers. Data stays |

**Going back:** `deploy` with an earlier commit hash in `OLD_VERSION`. The images still exist, so nothing is built. The database does not go back, so migrations must also work with the version before.

## The first deployment, later

These steps create things that **cost money** (see [P14-T01](P14-T01-aws-architecture.md)).

1. Create an IAM user for Jenkins without any rights, and note its ARN.
2. As an admin, once:

   ```bash
   cd infrastructure/terraform/bootstrap
   terraform init
   terraform apply -var deployer_arn=<ARN of the user>
   ```

3. Copy `app/example.tfvars.example` to `production.tfvars` and fill it in. Git ignores the file.
4. In Jenkins, create the credentials `aws-deployer` and `shopsphere-tfvars`, and a pipeline job for `Jenkinsfile.deploy`.
5. Run it with `plan`, then `prepare`, then `deploy`.
6. Confirm the mail from AWS about the alarms.
7. Create the first admin of AMS with a one-time task. It needs a small script of its own, because `ams.create_admin` asks for the password on the screen.

## To remove everything

```bash
cd infrastructure/terraform/app
terraform destroy -var-file=production.tfvars -var image_tag=0000000
```

This deletes the database, too. The registry and the state stay and cost cents.

## Why Jenkins and not GitHub Actions

The project already uses Jenkins. GitHub Actions could sign in to AWS without any stored key (OIDC). Here, Jenkins has one stored key, which can only take over the deploy role for two hours. If Jenkins ever runs on AWS, the key can go.

## Known limits

- **The pipeline has never run.** Only its syntax was checked.
- The first admin of AMS (step 7) is not automated.
- The pipeline does not look at the tests of `Jenkinsfile`. Deploy only a commit that has passed them.
- Building images for ARM on an Intel computer is slow.
