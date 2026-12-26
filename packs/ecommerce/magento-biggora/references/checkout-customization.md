# Magento 2 Checkout Customization

## Checkout Architecture

Magento 2 checkout is built entirely with UI components (KnockoutJS) and communicates with the backend via REST API calls. The checkout page is a single KnockoutJS application rendered by the `checkout_index_index` layout handle. Each step, form field, and display element is a UI component configured via XML and implemented in JavaScript.

### Checkout Page Layout

The checkout page layout is defined in `checkout_index_index.xml`. Magento core modules contribute their components to this layout. Custom modules extend it by adding or modifying components.

## Adding a Checkout Step

### Layout XML Configuration

Add a custom step to the checkout by extending `checkout_index_index.xml`:

```xml
<?xml version="1.0"?>
<page xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
      layout="checkout"
      xsi:noNamespaceSchemaLocation="urn:magento:framework:View/Layout/etc/page_configuration.xsd">
    <body>
        <referenceBlock name="checkout.root">
            <arguments>
                <argument name="jsLayout" xsi:type="array">
                    <item name="components" xsi:type="array">
                        <item name="checkout" xsi:type="array">
                            <item name="children" xsi:type="array">
                                <item name="steps" xsi:type="array">
                                    <item name="children" xsi:type="array">
                                        <item name="custom-step" xsi:type="array">
                                            <item name="component" xsi:type="string">
                                                VendorName_ModuleName/js/view/custom-step
                                            </item>
                                            <item name="sortOrder" xsi:type="string">3</item>
                                            <item name="children" xsi:type="array">
                                                <!-- Child components of the step -->
                                            </item>
                                        </item>
                                    </item>
                                </item>
                            </item>
                        </item>
                    </item>
                </argument>
            </arguments>
        </referenceBlock>
    </body>
</page>
```

### Step JavaScript Component

Create `view/frontend/web/js/view/custom-step.js`:

```javascript
define([
    'jquery',
    'ko',
    'uiComponent',
    'underscore',
    'Magento_Checkout/js/model/step-navigator'
], function ($, ko, Component, _, stepNavigator) {
    'use strict';

    return Component.extend({
        defaults: {
            template: 'VendorName_ModuleName/custom-step'
        },

        isVisible: ko.observable(true),

        initialize: function () {
            this._super();

            stepNavigator.registerStep(
                'custom_step',                        // Step code
                null,                                  // Step alias (null for new step)
                $t('Custom Step'),                     // Step title
                this.isVisible,                        // Visibility observable
                _.bind(this.navigate, this),            // Navigate callback
                this.sortOrder                         // Sort order (from layout XML)
            );

            return this;
        },

        navigate: function () {
            this.isVisible(true);
        },

        navigateToNextStep: function () {
            stepNavigator.next();
        },

        getCustomData: function () {
            // Return data collected in this step
            return {};
        }
    });
});
```

### Step Template

Create `view/frontend/web/template/custom-step.html`:

```html
<li id="custom-step" data-bind="fadeVisible: isVisible">
    <div class="step-title" data-bind="i18n: 'Custom Step'" data-role="title"></div>
    <div id="checkout-step-custom"
         class="step-content"
         data-role="content">

        <form data-bind="submit: navigateToNextStep">
            <div class="fieldset">
                <div class="field required">
                    <label class="label" for="custom-field">
                        <span data-bind="i18n: 'Custom Field'"></span>
                    </label>
                    <div class="control">
                        <input type="text"
                               id="custom-field"
                               name="custom_field"
                               class="input-text"
                               data-bind="value: customFieldValue"
                               data-validate="{required:true}"/>
                    </div>
                </div>
            </div>
            <div class="actions-toolbar">
                <div class="primary">
                    <button type="submit" class="button action continue primary">
                        <span data-bind="i18n: 'Continue'"></span>
                    </button>
                </div>
            </div>
        </form>
    </div>
</li>
```

## Adding Fields to Existing Checkout Steps

### Adding a Field to the Shipping Address Form

Use a `LayoutProcessor` plugin to add fields dynamically:

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Plugin\Checkout;

use Magento\Checkout\Block\Checkout\LayoutProcessorInterface;

class LayoutProcessorPlugin
{
    public function afterProcess(
        LayoutProcessorInterface $subject,
        array $jsLayout
    ): array {
        $customField = [
            'component' => 'Magento_Ui/js/form/element/abstract',
            'config' => [
                'customScope' => 'shippingAddress.custom_attributes',
                'template' => 'ui/form/field',
                'elementTmpl' => 'ui/form/element/input',
            ],
            'provider' => 'checkoutProvider',
            'dataScope' => 'shippingAddress.custom_attributes.delivery_instructions',
            'label' => __('Delivery Instructions'),
            'sortOrder' => 250,
            'validation' => [
                'required-entry' => false,
                'max_text_length' => 255,
            ],
            'visible' => true,
        ];

        $jsLayout['components']['checkout']['children']['steps']['children']
            ['shipping-step']['children']['shippingAddress']['children']
            ['shipping-address-fieldset']['children']['delivery_instructions'] = $customField;

        return $jsLayout;
    }
}
```

Register the plugin in `etc/frontend/di.xml`:

```xml
<type name="Magento\Checkout\Block\Checkout\LayoutProcessorInterface">
    <plugin name="vendorname_checkout_layout_processor"
            type="VendorName\ModuleName\Plugin\Checkout\LayoutProcessorPlugin"
            sortOrder="10"/>
</type>
```

## Custom Payment Method Renderer (JavaScript)

### Payment Method Registration

Register the payment renderer in `view/frontend/web/js/view/payment/custom-payment.js`:

```javascript
define([
    'uiComponent',
    'Magento_Checkout/js/model/payment/renderer-list'
], function (Component, rendererList) {
    'use strict';

    rendererList.push({
        type: 'vendorname_custompayment',
        component: 'VendorName_ModuleName/js/view/payment/method-renderer/custom-method'
    });

    return Component.extend({});
});
```

### Payment Method Renderer Component

Create `view/frontend/web/js/view/payment/method-renderer/custom-method.js`:

```javascript
define([
    'Magento_Checkout/js/view/payment/default',
    'jquery',
    'mage/url',
    'Magento_Checkout/js/action/place-order',
    'Magento_Checkout/js/model/full-screen-loader',
    'Magento_Checkout/js/model/payment/additional-validators'
], function (Component, $, urlBuilder, placeOrderAction, fullScreenLoader, additionalValidators) {
    'use strict';

    return Component.extend({
        defaults: {
            template: 'VendorName_ModuleName/payment/custom-method',
            transactionId: ''
        },

        getCode: function () {
            return 'vendorname_custompayment';
        },

        isActive: function () {
            return true;
        },

        getData: function () {
            return {
                'method': this.getCode(),
                'additional_data': {
                    'transaction_id': this.transactionId
                }
            };
        },

        getTitle: function () {
            return window.checkoutConfig.payment[this.getCode()].title;
        },

        getInstructions: function () {
            return window.checkoutConfig.payment[this.getCode()].instructions;
        },

        placeOrder: function (data, event) {
            var self = this;

            if (event) {
                event.preventDefault();
            }

            if (this.validate() && additionalValidators.validate()) {
                fullScreenLoader.startLoader();

                this.getPlaceOrderDeferredObject()
                    .done(function () {
                        self.afterPlaceOrder();
                    })
                    .fail(function () {
                        fullScreenLoader.stopLoader();
                    });
            }
        },

        afterPlaceOrder: function () {
            // Redirect to success page or external payment gateway
            window.location.replace(urlBuilder.build('checkout/onepage/success'));
        },

        validate: function () {
            return true;
        }
    });
});
```

### Payment Renderer Template

Create `view/frontend/web/template/payment/custom-method.html`:

```html
<div class="payment-method" data-bind="css: {'_active': (getCode() == isChecked())}">
    <div class="payment-method-title field choice">
        <input type="radio"
               name="payment[method]"
               class="radio"
               data-bind="attr: {'id': getCode()},
                          value: getCode(),
                          checked: isChecked,
                          click: selectPaymentMethod,
                          visible: isRadioButtonVisible()"/>
        <label class="label"
               data-bind="attr: {'for': getCode()}">
            <span data-bind="text: getTitle()"></span>
        </label>
    </div>

    <div class="payment-method-content">
        <!-- ko foreach: getRegion('messages') -->
        <!-- ko template: getTemplate() --><!-- /ko -->
        <!-- /ko -->

        <div class="payment-method-billing-address">
            <!-- ko foreach: $parent.getRegion(getBillingAddressFormName()) -->
            <!-- ko template: getTemplate() --><!-- /ko -->
            <!-- /ko -->
        </div>

        <p data-bind="html: getInstructions()"></p>

        <div class="actions-toolbar">
            <div class="primary">
                <button class="action primary checkout"
                        type="submit"
                        data-bind="click: placeOrder,
                                   attr: {title: $t('Place Order')},
                                   enable: (getCode() == isChecked())">
                    <span data-bind="i18n: 'Place Order'"></span>
                </button>
            </div>
        </div>
    </div>
</div>
```

### Register Payment Renderer in Layout

Add to `view/frontend/layout/checkout_index_index.xml`:

```xml
<referenceBlock name="checkout.root">
    <arguments>
        <argument name="jsLayout" xsi:type="array">
            <item name="components" xsi:type="array">
                <item name="checkout" xsi:type="array">
                    <item name="children" xsi:type="array">
                        <item name="steps" xsi:type="array">
                            <item name="children" xsi:type="array">
                                <item name="billing-step" xsi:type="array">
                                    <item name="children" xsi:type="array">
                                        <item name="payment" xsi:type="array">
                                            <item name="children" xsi:type="array">
                                                <item name="renders" xsi:type="array">
                                                    <item name="children" xsi:type="array">
                                                        <item name="vendorname-custompayment" xsi:type="array">
                                                            <item name="component" xsi:type="string">
                                                                VendorName_ModuleName/js/view/payment/custom-payment
                                                            </item>
                                                            <item name="methods" xsi:type="array">
                                                                <item name="vendorname_custompayment" xsi:type="array">
                                                                    <item name="isBillingAddressRequired"
                                                                          xsi:type="boolean">true</item>
                                                                </item>
                                                            </item>
                                                        </item>
                                                    </item>
                                                </item>
                                            </item>
                                        </item>
                                    </item>
                                </item>
                            </item>
                        </item>
                    </item>
                </item>
            </item>
        </argument>
    </arguments>
</referenceBlock>
```

## Totals and Collectors

### Custom Total Collector

Add a custom total to the quote by creating a collector class and configuring it in `etc/sales.xml`:

```xml
<?xml version="1.0"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:noNamespaceSchemaLocation="urn:magento:module:Magento_Sales:etc/sales.xsd">
    <section name="quote">
        <group name="totals">
            <item name="vendorname_custom_fee" instance="VendorName\ModuleName\Model\Total\CustomFee"
                  sort_order="450">
                <renderer name="vendorname_custom_fee"
                          instance="VendorName\ModuleName\Block\Sales\Order\Total\CustomFee"/>
            </item>
        </group>
    </section>
</config>
```

### Collector Implementation

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Model\Total;

use Magento\Quote\Api\Data\ShippingAssignmentInterface;
use Magento\Quote\Model\Quote;
use Magento\Quote\Model\Quote\Address\Total;
use Magento\Quote\Model\Quote\Address\Total\AbstractTotal;

class CustomFee extends AbstractTotal
{
    public function __construct()
    {
        $this->setCode('vendorname_custom_fee');
    }

    public function collect(
        Quote $quote,
        ShippingAssignmentInterface $shippingAssignment,
        Total $total
    ): self {
        parent::collect($quote, $shippingAssignment, $total);

        $items = $shippingAssignment->getItems();
        if (empty($items)) {
            return $this;
        }

        $fee = $this->calculateFee($quote);

        $total->setTotalAmount('vendorname_custom_fee', $fee);
        $total->setBaseTotalAmount('vendorname_custom_fee', $fee);
        $total->setCustomFee($fee);
        $total->setBaseCustomFee($fee);
        $quote->setData('vendorname_custom_fee', $fee);

        return $this;
    }

    public function fetch(Quote $quote, Total $total): array
    {
        return [
            'code' => $this->getCode(),
            'title' => __('Custom Fee'),
            'value' => $total->getData('vendorname_custom_fee') ?: 0,
        ];
    }

    public function getLabel(): \Magento\Framework\Phrase
    {
        return __('Custom Fee');
    }

    private function calculateFee(Quote $quote): float
    {
        // Business logic to calculate the custom fee
        return 5.00;
    }
}
```

### Frontend Total Display

Register a KnockoutJS component to display the total in checkout:

Create `view/frontend/web/js/view/checkout/summary/custom-fee.js`:

```javascript
define([
    'Magento_Checkout/js/view/summary/abstract-total',
    'Magento_Checkout/js/model/quote',
    'Magento_Catalog/js/price-utils'
], function (Component, quote, priceUtils) {
    'use strict';

    return Component.extend({
        defaults: {
            template: 'VendorName_ModuleName/checkout/summary/custom-fee'
        },

        totals: quote.getTotals(),

        isDisplayed: function () {
            return this.getValue() > 0;
        },

        getValue: function () {
            var total = this.totals();
            if (total && total.total_segments) {
                var segment = total.total_segments.find(function (s) {
                    return s.code === 'vendorname_custom_fee';
                });
                return segment ? segment.value : 0;
            }
            return 0;
        },

        getFormattedValue: function () {
            return priceUtils.formatPrice(this.getValue(), quote.getPriceFormat());
        }
    });
});
```

## Quote and Order Flow

The checkout process follows this data flow:

1. **Cart** -- Items are added to the quote (`quote` and `quote_item` tables).
2. **Shipping estimation** -- Customer enters address; shipping rates are collected via `collectRates()`.
3. **Shipping selection** -- Customer selects a shipping method; quote shipping address is updated.
4. **Payment selection** -- Customer selects a payment method and enters payment details.
5. **Place order** -- Quote is converted to an order via `QuoteManagement::submit()`. This triggers:
   - `sales_model_service_quote_submit_before` event
   - Payment authorization/capture
   - Order creation (`sales_order` table)
   - `checkout_submit_all_after` event
   - Quote deactivation (`is_active = 0`)
6. **Order processing** -- Admin or automated processes handle invoicing, shipment, and completion.

### Saving Custom Data from Checkout to Order

Use an observer or plugin on the quote-to-order conversion:

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Observer;

use Magento\Framework\Event\Observer;
use Magento\Framework\Event\ObserverInterface;

class SaveCustomDataToOrder implements ObserverInterface
{
    public function execute(Observer $observer): void
    {
        /** @var \Magento\Sales\Model\Order $order */
        $order = $observer->getEvent()->getData('order');

        /** @var \Magento\Quote\Model\Quote $quote */
        $quote = $observer->getEvent()->getData('quote');

        $order->setData(
            'vendorname_custom_fee',
            $quote->getData('vendorname_custom_fee')
        );
    }
}
```

Register in `etc/events.xml`:

```xml
<event name="sales_model_service_quote_submit_before">
    <observer name="vendorname_save_custom_data"
              instance="VendorName\ModuleName\Observer\SaveCustomDataToOrder"/>
</event>
```
