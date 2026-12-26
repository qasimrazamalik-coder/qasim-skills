# Admin Panel and Twig Customization

## Admin Panel Architecture

The Sylius admin panel is built with Symfony controllers, Twig templates, the Sylius Grid system, and Semantic UI (Fomantic UI) as the CSS framework. The admin uses a consistent layout with a sidebar menu, breadcrumbs, flash messages, and content area. Plugins extend the admin by adding menu items, grid pages, form fields, template blocks, and custom pages.

### Admin Routing

Register admin routes for plugin resources:

```yaml
# src/Resources/config/routing/admin.yml
acme_bonus_points_admin:
    resource: |
        alias: acme_bonus_points.bonus_points
        section: admin
        templates: "@SyliusAdmin\\Crud"
        redirect: update
        grid: acme_bonus_points_admin_bonus_points
        vars:
            all:
                subheader: acme_bonus_points.ui.manage_bonus_points
            index:
                icon: star
    type: sylius.resource
```

Import the routes in the plugin's main routing file:

```yaml
# src/Resources/config/routing.yml
acme_bonus_points_admin:
    resource: 'routing/admin.yml'
    prefix: /admin
```

### Admin Controllers

For standard CRUD operations, use the auto-generated `ResourceController`. For custom admin pages, create standard Symfony controllers:

```php
namespace Acme\SyliusBonusPointsPlugin\Controller;

use Symfony\Bundle\FrameworkBundle\Controller\AbstractController;
use Symfony\Component\HttpFoundation\Response;

final class BonusPointsDashboardController extends AbstractController
{
    public function __construct(
        private BonusPointsStatisticsProviderInterface $statisticsProvider,
    ) {}

    public function indexAction(): Response
    {
        return $this->render('@AcmeSyliusBonusPointsPlugin/Admin/BonusPoints/dashboard.html.twig', [
            'statistics' => $this->statisticsProvider->getStatistics(),
        ]);
    }
}
```

## Template Events (Sylius UI Blocks)

Template events are the primary mechanism for injecting content into Sylius templates without overriding them. Sylius defines events at strategic locations in admin and shop templates. Plugins register blocks that render at those event locations.

### How Template Events Work

Sylius templates contain `sylius_template_event` calls:

```twig
{# In Sylius admin product show template #}
{{ sylius_template_event('sylius.admin.product.show.content', {'product': product}) }}
```

Plugins register blocks for these events through configuration:

```yaml
# src/Resources/config/config.yml
sylius_ui:
    events:
        sylius.admin.product.show.content:
            blocks:
                bonus_points_info:
                    template: '@AcmeSyliusBonusPointsPlugin/Admin/Product/Show/_bonusPoints.html.twig'
                    priority: 15
```

### Common Admin Template Events

| Event Name | Location | Use Case |
|---|---|---|
| `sylius.admin.product.show.content` | Product detail page content | Display product-specific plugin data |
| `sylius.admin.product.create.content` | Product creation form | Add fields to product creation |
| `sylius.admin.product.update.content` | Product edit form | Add fields to product editing |
| `sylius.admin.order.show.content` | Order detail page | Display order-related plugin data |
| `sylius.admin.order.show.after_summary` | After order summary | Add order-level information |
| `sylius.admin.customer.show.content` | Customer detail page | Display customer plugin data |
| `sylius.admin.layout.stylesheets` | Admin head section | Add custom CSS |
| `sylius.admin.layout.javascripts` | Admin footer scripts | Add custom JavaScript |

### Common Shop Template Events

| Event Name | Location | Use Case |
|---|---|---|
| `sylius.shop.product.show.content` | Product page content | Display product information |
| `sylius.shop.product.show.after_add_to_cart` | After add-to-cart button | Add related information |
| `sylius.shop.cart.summary.content` | Cart summary | Display cart-level plugin data |
| `sylius.shop.checkout.complete.content` | Checkout confirmation | Add checkout information |
| `sylius.shop.layout.stylesheets` | Shop head section | Add custom CSS |
| `sylius.shop.layout.javascripts` | Shop footer scripts | Add custom JavaScript |
| `sylius.shop.account.dashboard.content` | Customer account dashboard | Add account features |

### Block Priority

Higher priority blocks render first. Use priorities to control ordering when multiple plugins target the same event:

- **20+** -- Render before most plugins
- **10** -- Default priority
- **1-9** -- Render after other plugins
- **Negative** -- Render last

### Conditional Blocks

Pass context variables from the event to the block template:

```twig
{# @AcmeSyliusBonusPointsPlugin/Admin/Product/Show/_bonusPoints.html.twig #}
{% if product.bonusPoints is defined and product.bonusPoints > 0 %}
<div class="ui segment">
    <h4 class="ui header">{{ 'acme_bonus_points.ui.bonus_points'|trans }}</h4>
    <p>{{ product.bonusPoints }} {{ 'acme_bonus_points.ui.points'|trans }}</p>
</div>
{% endif %}
```

## Twig Block Overrides

For cases where template events are insufficient, override specific Twig blocks from Sylius templates. Sylius templates define named blocks that can be overridden by child templates.

### Override Mechanism

Create a template in the plugin's `templates/bundles/SyliusAdminBundle/` or `templates/bundles/SyliusShopBundle/` directory matching the original template path:

```
src/Resources/views/bundles/SyliusAdminBundle/Product/Show/_content.html.twig
```

This completely replaces the original template. To extend rather than replace, use `{% extends %}`:

```twig
{# Override a specific block while keeping the rest #}
{% extends '@!SyliusAdmin/Product/Show/_content.html.twig' %}

{% block product_details %}
    {{ parent() }}
    <div class="ui segment">
        <h4>Bonus Points: {{ product.bonusPoints }}</h4>
    </div>
{% endblock %}
```

The `@!SyliusAdmin` prefix (with exclamation mark) references the original bundle template, avoiding infinite recursion.

### When to Use Block Overrides vs Template Events

- **Use template events** when adding new content alongside existing content. This is non-destructive and compatible with other plugins.
- **Use block overrides** when modifying existing content structure that template events cannot reach. Be aware that only one plugin can override a given template -- multiple overrides conflict.

## Sonata Blocks

Sylius uses Sonata Block Bundle for rendering reusable content blocks in the admin dashboard and other pages.

### Creating a Dashboard Block

```php
namespace Acme\SyliusBonusPointsPlugin\Block;

use Sonata\BlockBundle\Block\BlockContextInterface;
use Sonata\BlockBundle\Block\Service\AbstractBlockService;
use Symfony\Component\HttpFoundation\Response;
use Symfony\Component\OptionsResolver\OptionsResolver;

final class BonusPointsSummaryBlock extends AbstractBlockService
{
    public function __construct(
        private BonusPointsStatisticsProviderInterface $statisticsProvider,
    ) {}

    public function execute(
        BlockContextInterface $blockContext,
        ?Response $response = null,
    ): Response {
        $statistics = $this->statisticsProvider->getStatistics();

        return $this->renderResponse(
            '@AcmeSyliusBonusPointsPlugin/Admin/Block/bonusPointsSummary.html.twig',
            [
                'block' => $blockContext->getBlock(),
                'statistics' => $statistics,
            ],
            $response,
        );
    }

    public function configureSettings(OptionsResolver $resolver): void
    {
        $resolver->setDefaults([
            'template' => '@AcmeSyliusBonusPointsPlugin/Admin/Block/bonusPointsSummary.html.twig',
        ]);
    }
}
```

Register the block service:

```xml
<service id="acme_bonus_points.block.summary"
         class="Acme\SyliusBonusPointsPlugin\Block\BonusPointsSummaryBlock">
    <argument type="service" id="acme_bonus_points.statistics_provider"/>
    <tag name="sonata.block"/>
</service>
```

### Adding Blocks to the Dashboard

Add the block to the Sylius admin dashboard through template event configuration:

```yaml
sylius_ui:
    events:
        sylius.admin.dashboard.content:
            blocks:
                bonus_points_summary:
                    template: '@AcmeSyliusBonusPointsPlugin/Admin/Dashboard/_bonusPointsSummary.html.twig'
                    priority: 5
```

## JavaScript Widgets

### Adding JavaScript to Admin Pages

Inject JavaScript files or inline scripts using template events:

```yaml
sylius_ui:
    events:
        sylius.admin.layout.javascripts:
            blocks:
                bonus_points_js:
                    template: '@AcmeSyliusBonusPointsPlugin/Admin/Layout/_javascripts.html.twig'
                    priority: 5
```

```twig
{# _javascripts.html.twig #}
<script src="{{ asset('bundles/acmesyliusbonuspointsplugin/js/bonus-points.js') }}"></script>
```

### Webpack Encore Integration

For complex JavaScript, use Webpack Encore. Add an entry in the plugin's `webpack.config.js`:

```javascript
// webpack.config.js
const Encore = require('@symfony/webpack-encore');

Encore
    .setOutputPath('src/Resources/public/build')
    .setPublicPath('/bundles/acmesyliusbonuspointsplugin/build')
    .addEntry('bonus-points-admin', './assets/admin/js/bonus-points.js')
    .addStyleEntry('bonus-points-admin-styles', './assets/admin/css/bonus-points.scss');

module.exports = Encore.getWebpackConfig();
```

Install plugin assets: `bin/console assets:install --symlink`

### Stimulus Controllers

Sylius 2.0 adopts Stimulus (via Symfony UX) for JavaScript interactions. Write Stimulus controllers for reactive behavior:

```javascript
// assets/admin/controllers/bonus_points_controller.js
import { Controller } from '@hotwired/stimulus';

export default class extends Controller {
    static targets = ['pointsInput', 'preview'];
    static values = { rate: Number };

    calculate() {
        const points = parseInt(this.pointsInputTarget.value) || 0;
        const discount = (points * this.rateValue / 100).toFixed(2);
        this.previewTarget.textContent = `Discount: $${discount}`;
    }
}
```

## Grid Customization

### Adding Columns to Existing Grids

Extend Sylius core grids using the grid configuration:

```yaml
sylius_grid:
    grids:
        sylius_admin_order:
            fields:
                bonusPointsUsed:
                    type: twig
                    label: acme_bonus_points.ui.points_used
                    path: .
                    options:
                        template: '@AcmeSyliusBonusPointsPlugin/Admin/Grid/Field/bonusPointsUsed.html.twig'
                    position: 50
```

### Custom Grid Actions

Add custom actions to grid rows:

```yaml
sylius_grid:
    grids:
        sylius_admin_customer:
            actions:
                item:
                    view_bonus_points:
                        type: show
                        label: acme_bonus_points.ui.view_points
                        options:
                            link:
                                route: acme_bonus_points_admin_customer_bonus_points
                                parameters:
                                    customerId: resource.id
```

### Bulk Actions

Add bulk actions for operations on multiple resources:

```yaml
sylius_grid:
    grids:
        acme_bonus_points_admin_bonus_points:
            actions:
                bulk:
                    expire:
                        type: custom
                        label: acme_bonus_points.ui.expire_selected
                        options:
                            link:
                                route: acme_bonus_points_admin_bulk_expire
```

## Form Themes

### Customizing Form Rendering

Apply Twig form themes to control how plugin form fields render:

```twig
{# @AcmeSyliusBonusPointsPlugin/Admin/Form/theme.html.twig #}
{% block bonus_points_widget %}
<div class="ui labeled input">
    <div class="ui label">Points</div>
    {{ form_widget(form, {'attr': {'class': 'bonus-points-input'}}) }}
</div>
{% endblock %}
```

Register the form theme in the template:

```twig
{% form_theme form '@AcmeSyliusBonusPointsPlugin/Admin/Form/theme.html.twig' %}
```

Or globally through configuration:

```yaml
twig:
    form_themes:
        - '@AcmeSyliusBonusPointsPlugin/Admin/Form/theme.html.twig'
```

### Semantic UI Form Styling

Sylius admin uses Semantic UI form styling. Match the existing admin style in custom form templates:

```twig
<div class="ui segment">
    <h4 class="ui dividing header">{{ 'acme_bonus_points.ui.configuration'|trans }}</h4>
    <div class="two fields">
        {{ form_row(form.pointsPerDollar) }}
        {{ form_row(form.minimumRedemption) }}
    </div>
</div>
```

## Translations

### Translation File Structure

Place translation files in `src/Resources/translations/`:

```yaml
# src/Resources/translations/messages.en.yml
acme_bonus_points:
    ui:
        bonus_points: Bonus Points
        manage_bonus_points: Manage Bonus Points
        points: Points
        points_used: Points Used
        view_points: View Points
    form:
        bonus_points: Bonus Points
        points_per_dollar: Points Per Dollar
        minimum_redemption: Minimum Redemption
    flash:
        points_added: Bonus points added successfully.
        points_redeemed: Points redeemed successfully.
```

### Translation Key Conventions

- Prefix all keys with the plugin identifier: `acme_bonus_points.`
- Use `ui.` for labels and display text.
- Use `form.` for form field labels.
- Use `flash.` for flash messages.
- Use `email.` for email template content.
- Use `validator.` for validation error messages.

## Email Customization

### Adding Custom Email Templates

Register custom email events and templates for plugin notifications:

```yaml
# src/Resources/config/emails.yml
sylius_mailer:
    emails:
        bonus_points_awarded:
            subject: acme_bonus_points.email.bonus_points_awarded.subject
            template: '@AcmeSyliusBonusPointsPlugin/Email/bonusPointsAwarded.html.twig'
            sender:
                name: '%sylius_mailer.sender.name%'
                address: '%sylius_mailer.sender.address%'
```

### Email Template Structure

Follow Sylius email template conventions using the base email layout:

```twig
{# @AcmeSyliusBonusPointsPlugin/Email/bonusPointsAwarded.html.twig #}
{% extends '@SyliusMailer/Email/base.html.twig' %}

{% block subject %}
    {{ 'acme_bonus_points.email.bonus_points_awarded.subject'|trans }}
{% endblock %}

{% block body %}
<p>{{ 'acme_bonus_points.email.dear_customer'|trans({'%name%': order.customer.firstName}) }},</p>
<p>{{ 'acme_bonus_points.email.points_awarded_message'|trans({'%points%': points}) }}</p>
{% endblock %}
```

### Sending Emails

Use the Sylius email sender service to dispatch plugin emails:

```php
namespace Acme\SyliusBonusPointsPlugin\EventListener;

use Sylius\Component\Mailer\Sender\SenderInterface;

final class BonusPointsEmailListener
{
    public function __construct(
        private SenderInterface $emailSender,
    ) {}

    public function sendPointsAwardedEmail(BonusPointsEvent $event): void
    {
        $bonusPoints = $event->getBonusPoints();
        $customer = $bonusPoints->getCustomer();

        $this->emailSender->send(
            'bonus_points_awarded',
            [$customer->getEmail()],
            [
                'order' => $bonusPoints->getOrder(),
                'points' => $bonusPoints->getPoints(),
                'customer' => $customer,
            ],
        );
    }
}
```

## Custom Admin Pages

### Building Non-CRUD Admin Pages

For admin pages that do not follow the standard resource CRUD pattern (dashboards, reports, configuration panels), create standard Symfony controllers and templates:

```php
namespace Acme\SyliusBonusPointsPlugin\Controller;

use Symfony\Bundle\FrameworkBundle\Controller\AbstractController;
use Symfony\Component\HttpFoundation\Response;

final class BonusPointsReportController extends AbstractController
{
    public function __construct(
        private ReportGeneratorInterface $reportGenerator,
    ) {}

    public function indexAction(): Response
    {
        return $this->render(
            '@AcmeSyliusBonusPointsPlugin/Admin/Report/index.html.twig',
            [
                'report' => $this->reportGenerator->generate(),
            ],
        );
    }
}
```

### Admin Layout Integration

Extend the Sylius admin layout for custom pages to maintain visual consistency:

```twig
{# @AcmeSyliusBonusPointsPlugin/Admin/Report/index.html.twig #}
{% extends '@SyliusAdmin/layout.html.twig' %}

{% block title %}{{ 'acme_bonus_points.ui.report'|trans }} {{ parent() }}{% endblock %}

{% block content %}
<div class="ui segment">
    <h2 class="ui header">
        <i class="chart bar icon"></i>
        <div class="content">
            {{ 'acme_bonus_points.ui.bonus_points_report'|trans }}
        </div>
    </h2>

    <table class="ui celled table">
        <thead>
            <tr>
                <th>{{ 'sylius.ui.customer'|trans }}</th>
                <th>{{ 'acme_bonus_points.ui.total_points'|trans }}</th>
                <th>{{ 'acme_bonus_points.ui.points_redeemed'|trans }}</th>
            </tr>
        </thead>
        <tbody>
            {% for row in report.rows %}
            <tr>
                <td>{{ row.customerEmail }}</td>
                <td>{{ row.totalPoints }}</td>
                <td>{{ row.pointsRedeemed }}</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</div>
{% endblock %}
```

## Asset Management

### Publishing Plugin Assets

Place public assets (CSS, JavaScript, images) in `src/Resources/public/`. Install them into the application's `public/bundles/` directory:

```bash
bin/console assets:install --symlink
```

The assets become available at `/bundles/acmesyliusbonuspointsplugin/`.

### Asset Organization

```
src/Resources/public/
    css/
        bonus-points.css
    js/
        bonus-points.js
    images/
        bonus-icon.svg
```

### Cache Busting

Use Symfony's asset versioning for cache busting in production. Reference assets through the `asset()` Twig function:

```twig
<link rel="stylesheet" href="{{ asset('bundles/acmesyliusbonuspointsplugin/css/bonus-points.css') }}">
```

For Webpack Encore builds, use `encore_entry_link_tags()` and `encore_entry_script_tags()` which include content hashes automatically.

## Flash Messages

### Displaying Flash Messages

Sylius uses the Symfony flash message system for user notifications. Set flash messages in controllers or event listeners:

```php
$this->addFlash('success', 'acme_bonus_points.flash.points_added');
$this->addFlash('error', 'acme_bonus_points.flash.insufficient_points');
$this->addFlash('info', 'acme_bonus_points.flash.points_expiring_soon');
```

The Sylius admin layout renders flash messages automatically. No additional template work is needed for standard flash message display.

### Flash Messages in Resource Controllers

The ResourceBundle sets flash messages automatically for CRUD operations. Customize the message keys in the routing configuration:

```yaml
acme_bonus_points_admin_bonus_points:
    resource: |
        alias: acme_bonus_points.bonus_points
        section: admin
        templates: "@SyliusAdmin\\Crud"
        vars:
            all:
                subheader: acme_bonus_points.ui.manage_bonus_points
                templates:
                    form: '@AcmeSyliusBonusPointsPlugin/Admin/BonusPoints/_form.html.twig'
    type: sylius.resource
```

## Accessibility and Responsiveness

### Admin Panel Standards

The Sylius admin panel uses Semantic UI components. When creating custom admin pages, follow these guidelines:

- Use Semantic UI grid system (`ui grid`, `column`) for responsive layouts.
- Include `aria-label` attributes on interactive elements.
- Use the `<label>` element for all form inputs with proper `for` attribute binding.
- Test admin pages at common breakpoints (1024px, 1280px, 1920px).
- Use Semantic UI's `icon` class for consistent iconography -- browse the Semantic UI icon reference for available icons.
