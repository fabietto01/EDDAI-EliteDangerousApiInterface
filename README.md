# EDDAI-EliteDangerousApiInterface
A web API and web application for searching information for the game Elite Dangerous

## Project Description

This is an open-source project written in Python, Django, Django REST Framework, and Celery, while the web interface will be developed in Vue.js. Currently, the project is still in development and features an alpha version with the API available on the main branch at the URL [eddai.italiangamingsystem.it](http://eddai.italiangamingsystem.it).

## How It Works

1. **Data Collection**: EDDAI collects data from [EDDN](https://github.com/EDCD/EDDN), processes and saves the information in the database. It is also possible to send data through the available APIs.
2. **Data Access**: Users can access the data through API endpoints, which provide structured and easy-to-use information. Additionally, it will be possible to access the data through a web application.

## Development Guide

### Celery and RabbitMQ delayed retries

The default configuration declares the existing `default`, `ed_dbsync`, and
`admin` queues as quorum queues bound to the new `eddai.tasks` topic exchange,
with publisher confirms enabled. Celery detects quorum queues and configures
native delayed delivery for ETA tasks and retries.

Before enabling delayed delivery in production:

1. Verify RabbitMQ supports quorum queue TTL and at-least-once dead lettering
   (RabbitMQ 3.10 or later), and check disk, memory, queue limits, and vhost
   permissions for Celery's delayed queues and exchanges.
2. Verify all three existing queues really are quorum queues with compatible
   declaration arguments. If any are classic, they cannot be converted in
   place: drain or safely migrate their pending messages and create quorum
   queues before deployment. Back up and account for unacknowledged and delayed
   work; do not delete pending messages. Existing queue names are retained.
3. Before starting upgraded workers, declare **all three queues**, even when a
   worker consumes only one with `-Q`. Celery binds all configured queues to
   delayed delivery at startup; missing queues can leave bindings absent while
   the worker continues running. With the production settings and credentials
   loaded, run this once from the application directory:

   ```sh
   python manage.py shell -c '
   from eddai_EliteDangerousApiInterface.celery import app
   with app.connection_for_write() as connection:
       for queue in app.amqp.queues.values():
           queue(connection).declare()
   '
   ```

   Start upgraded workers, check their delayed-delivery setup logs and
   bindings, and only then enable upgraded producers and beat. Coordinate all
   processes: preserve old direct exchanges and bindings until old producers
   and pending work are drained. Review database-stored beat routing overrides
   and external publishers. Use a maintenance window or a tested phased
   migration; verify both old and new paths before removing old bindings.
4. Test real initial ETA tasks and analysis retries against RabbitMQ, including
   routing, worker restarts, broker node loss, delayed queue capacity, and
   duplicate handling. RabbitMQ 4.x quorum queues have a default delivery
   limit; review dead-letter handling and redelivery policy to avoid losing
   repeatedly returned messages.
5. Review the worker `--autoscale` configuration: Celery documents limitations
   with quorum queues. Monitor worker RAM, RabbitMQ unacknowledged messages,
   delayed queues, and setup warnings. Keep the temporary six-hour
   `consumer_timeout` until the replacement has been validated.

The Redis client and gevent versions are updated alongside Celery: Kombu 5.7's
Redis extra requires redis-py 6.4 or newer, and Celery 5.7's gevent extra
specifies gevent 26.9.0. Celery 5.7 requires Python 3.10 or newer; this project
uses Python 3.11. Celery's task routing attributes and `task_sent` signal are
deprecated for removal in 6.0; use `task_routes` and publishing signals instead.

See the [Celery RabbitMQ guide](https://docs.celeryq.dev/en/v5.7.0/getting-started/backends-and-brokers/rabbitmq.html)
and [deprecation timeline](https://docs.celeryq.dev/en/v5.7.0/internals/deprecation.html).

### Setting Up the Development Environment (Recommended: Dev Containers)

The easiest and recommended way to set up the development environment is using Dev Containers. This approach automatically configures all necessary dependencies (RabbitMQ, Redis, PostGIS) in an isolated container environment.

#### 1. Prerequisites

Before starting, ensure you have the following installed:
- [Visual Studio Code](https://code.visualstudio.com/)
- [Docker](https://www.docker.com/products/docker-desktop)
- [Git](https://git-scm.com/)

#### 2. Clone the Repository

```sh
git clone https://github.com/yourusername/EDDAI-EliteDangerousApiInterface.git
cd EDDAI-EliteDangerousApiInterface
```

#### 3. Setup Dev Container

##### 3.1 Install the Dev Containers Extension

1. **Open Visual Studio Code**
2. **Install the Dev Containers extension**:
    - Go to the Extensions view in Visual Studio Code (`Ctrl+Shift+X`)
    - Search for `Dev Containers` (by Microsoft)
    - Click Install

##### 3.2 Open Project in Dev Container

1. **Open the project folder** in Visual Studio Code:
    ```sh
    code .
    ```

2. **Start the Dev Container**:
    - Open the Command Palette (`Ctrl+Shift+P`)
    - Type and select `Dev Containers: Reopen in Container`
    - Wait for the container to build and initialize (this may take a few minutes on first run)

The Dev Container will automatically:
- Set up a PostgreSQL database with PostGIS extension
- Configure RabbitMQ for Celery task queue
- Set up Redis for caching and Celery backend
- Install all Python dependencies from `environment.yml`
- Configure the development environment

#### 4. Alternative Setup (Without Dev Containers - Not Recommended)

If you prefer to develop without using containers, you can set up your environment manually. This method is not recommended due to the complexity of managing dependencies and configurations.

##### 4.1 Install Backend Dependencies

Install the backend dependencies using Docker with a docker-compose file. Create a `docker-compose.yml` file in your project root:

```yaml
services:
    rabbitmq:
        image: rabbitmq:3.11.13-management
        ports:
            - "5672:5672"
            - "15672:15672"
        environment:
            TZ: UTC
            RABBITMQ_DEFAULT_USER: user
            RABBITMQ_DEFAULT_PASS: password
    redis_result_backend:
        image: redis:6.2.12
        ports:
            - "6379:6379"
        environment:
            TZ: UTC
    redis_cache:
        image: redis:6.2.12
        ports:
            - "6379:6379"
        environment:
            TZ: UTC
    db:
        image: "postgis/postgis:16-3.4"
        environment:
            TZ: UTC
            POSTGRES_DB: eddai
            POSTGRES_USER: user
            POSTGRES_PASSWORD: password
        ports:
            - "5432:5432"
```

##### 4.2 Install Python Environment

1. **Install Miniconda**:
    - Download and install Miniconda from the [official website](https://docs.conda.io/en/latest/miniconda.html)

2. **Create and Configure the Conda Environment**:
    ```sh
    conda env create -f eddai_EliteDangerousApiInterface/environment.yml
    conda activate eddai
    ```

#### 5. Configure Environment Variables

Before running the application, you need to set up the environment variables. This can be done by copying the `.env.template` file and creating a new `.env` file where you will set your environment-specific variables.

1. **Copy the `.env.template` file**:
    ```sh
    cp .env.template .env
    ```

2. **Edit the `.env` file**:
    Open the `.env` file in your preferred text editor and set the necessary environment variables according to your development setup.

#### 6. Database Initialization

After setting up the environment, you need to initialize the database. This involves cleaning the database, applying migrations, and importing initial data from fixtures. You can do this using Django's management commands.

1. **Clean the Database**:
    ```sh
    python manage.py flush --no-input
    ```

2. **Apply Migrations**:
    ```sh
    python manage.py migrate
    ```

3. **Import Initial Data**:
    ```sh
    python manage.py loaddata user economy system body bgs exploration material mining station
    ```

4. **Creating a Django superuser**:
    ```sh
    python manage.py createsuperuser --username admin
    ```

These commands will ensure that your database is properly set up and ready for development.

#### 7. Start the Server

You can start the server using Visual Studio Code's debugging feature or through the terminal. Visual Studio Code is already configured for this project, so it is the recommended choice.

##### 7.1 Using Visual Studio Code Debugging (Recommended)

1. **Open the Debug View**:
    - Click on the Debug icon in the Activity Bar on the side of Visual Studio Code.
    - Alternatively, you can use the shortcut `Ctrl+Shift+D`.

2. **Start Debugging**:
    - Click the green play button at the top of the Debug panel.
    - Select the debug configuration named `Django/Celery Workers`.
    - This will start the Django development server along with the three Celery workers and the Celery beat scheduler with the debugger attached.

##### 7.2 Using the Terminal

If you prefer to start the server through the terminal, you can do so with the following command:

```sh
python manage.py runserver
```

To start the three Celery workers and the Celery beat scheduler, use the following commands in separate terminal windows:

1. Start the first Celery worker:
    ```sh
    python celery -A eddai_EliteDangerousApiInterface worker -l Debug -P gevent --autoscale 50,5 -Q default -n WorkerTasck@%h
    ```

2. Start the second Celery worker:
    ```sh
    python celery -A eddai_EliteDangerousApiInterface worker -l Debug -P gevent --autoscale 50,5 -Q admin -n WorkerAdmin@%h
    ```

3. Start the third Celery worker:
    ```sh
    python celery -A eddai_EliteDangerousApiInterface worker -l Debug -P gevent --autoscale 50,5 -Q eddn -n WorkerEddn@%h
    ```

4. Start the Celery beat scheduler:
    ```sh
    python celery -A eddai_EliteDangerousApiInterface beat -l Debug --scheduler django_celery_beat.schedulers:DatabaseSchedule
    ```

This will start the Django development server, and you can access the application at `http://127.0.0.1:8000/`.

Using Visual Studio Code's debugging feature is recommended as it provides a more integrated development experience.

## Disclaimer

EDDAI is not managed or affiliated with the game developer - Frontier Developments.