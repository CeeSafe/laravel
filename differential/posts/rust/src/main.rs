//! The posts handlers of Laravel for Rust's handlers and models guides, as a resource: list, show, store, update and
//! destroy, with route model binding, validation, redirects and the error page.
use std::process::ExitCode;

use laravel::http::Request;
use laravel::inertia::{self, Props, props};
use laravel::prelude::*;

laravel::db::migrations!(fn migrations = "database/migrations");

#[laravel::model::model]
pub struct Post {
    pub id: i64,
    pub title: String,
    pub body: String,
}

mod posts {
    use laravel::inertia::{self, Page, props};
    use laravel::model::{create, update};
    use laravel::prelude::*;

    use super::Post;

    #[laravel::input(fills = Post)]
    #[validate(anyone)]
    pub struct PostInput {
        #[validate(required, max_length(255))]
        pub title: String,
        #[validate(required)]
        pub body: String,
    }

    pub async fn index() -> laravel::Result<Page> {
        let posts = Post::all().await?;

        Ok(inertia::render("Posts/Index", props! { posts }))
    }

    pub async fn show(post: Post) -> Page {
        inertia::render("Posts/Show", props! { post })
    }

    pub async fn store(Valid(input): Valid<PostInput>) -> laravel::Result<Redirect> {
        let post = create!(Post { ..input }).await?;

        Ok(redirect!(show, &post))
    }

    pub async fn update(mut post: Post, Valid(input): Valid<PostInput>) -> laravel::Result<Redirect> {
        update!(post { ..input }).await?;

        Ok(redirect!(show, &post))
    }

    pub async fn destroy(post: Post) -> laravel::Result<Redirect> {
        post.delete().await?;

        Ok(redirect!(index))
    }
}

struct HandleInertiaRequests;

impl inertia::Middleware for HandleInertiaRequests {
    async fn share(&self, _request: &Request) -> laravel::Result<Props> {
        Ok(props! {
            name => laravel::config().app.name.clone(),
        })
    }

    fn error_page(&self) -> Option<&str> {
        Some("Error")
    }
}

fn main() -> ExitCode {
    Application::configure()
        .with_migrations(migrations())
        .with_routing(|routing, _| {
            routing.web(|route| {
                route.get("/posts", posts::index);
                route.post("/posts", posts::store);
                route.get("/posts/{post}", posts::show);
                route.put("/posts/{post}", posts::update);
                route.delete("/posts/{post}", posts::destroy);
            });
        })
        .with_middleware(|middleware, _| {
            middleware.web(|web| {
                web.append(inertia::middleware(HandleInertiaRequests));
            });
        })
        .run()
}
